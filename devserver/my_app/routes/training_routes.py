import time
import json
import traceback
import subprocess
import requests
from typing import List, Optional, Tuple
from flask import Blueprint, request, jsonify, Response, stream_with_context
from my_app.lab.auth_service import current_user, is_course_educator, is_place, require_role
from my_app.lab.db import SessionLocal
from my_app.lab.models import Role
from my_app.services import lora_register
from my_app.services.safety_gate import check_intake, check_intake_texts
from my_app.services.safety_level_resolver import resolve_safety_level
from my_app.services.training_service import (
    PicturesRefused,
    _safe_project_name,
    min_required_vram_gb,
    read_project_owner,
    training_service,
)

# Define Blueprint
training_bp = Blueprint('training', __name__)


# ============================================================================
# WHO MAY ACT ON A TRAINING (UCD-591, F1.1)
# ============================================================================
# Reading is every signed-in session's (the sign-in gate, lab/sign_in_gate.py):
# setup, estimate, card, status, progress, listing. What frees the card,
# describes, starts, stops or deletes is a course leader's or an admin's
# (`require_role(Role.educator)`; the settings session passes as the admin).
# Stopping and deleting a project is, on top of that, the business of whoever
# trained it, the leader of the course it was trained in, or an admin.

def _forbidden():
    return jsonify({"success": False, "error": "Forbidden"}), 403


def _project_claims(safe_name: str) -> List[Tuple[Optional[int], Optional[int]]]:
    """(owner_id, course_id) of everything that names `safe_name`: its
    dataset's owner file and the register rows of its adapter files."""
    claims = []
    owner = read_project_owner(safe_name)
    if owner is not None:
        claims.append((owner["owner_id"], owner["course_id"]))
    claims.extend(
        (row.owner_id, row.course_id)
        for row in lora_register.register_rows()
        if lora_register.belongs_to_project(row.file, safe_name)
    )
    return claims


def _may_act_for(user, claims) -> bool:
    """An admin always; otherwise the one a claim names as owner, or the
    leader of the course a claim names. A project nobody claims is the
    admin's alone. A place acts for none: it has no account (UCD-615
    Stage 1), and the id it acts under names no owner."""
    if user is None or is_place(user):
        return False
    if user.role == Role.admin:
        return True
    for owner_id, course_id in claims:
        if owner_id is not None and owner_id == user.id:
            return True
        if course_id is not None and is_course_educator(user, course_id):
            return True
    return False


def _offered_to_session(items):
    """The listing as a session that is not the admin's may see it: a
    project the register names, where one of its rows is offered to the
    session (`lora_register._offered`); a project only its owner file names,
    to its owner and to its course; a project nothing names (unregistered
    stock from before the owner file), to everybody."""
    course_id, user_id = lora_register.session_scope()
    rows = lora_register.register_rows()
    owners = {}
    kept = []
    for item in items:
        project = item.get("project")
        named = [row for row in rows if lora_register.belongs_to_project(row.file, project)]
        if named:
            if any(lora_register._offered(row, course_id, user_id) for row in named):
                kept.append(item)
            continue
        if project not in owners:
            owners[project] = read_project_owner(project) if project else None
        owner = owners[project]
        if owner is None:
            kept.append(item)
        elif (user_id is not None and owner["owner_id"] == user_id) or (
            course_id is not None and owner["course_id"] == course_id
        ):
            kept.append(item)
    return kept


# ============================================================================
# VRAM MANAGEMENT ENDPOINTS
# ============================================================================

@training_bp.route('/api/training/check-vram', methods=['GET'])
def check_vram():
    """
    Check current GPU VRAM status.
    Returns total, used, and free VRAM in GB.
    """
    try:
        # Query nvidia-smi for memory info
        result = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free",
             "--format=csv,noheader,nounits"],
            encoding="utf-8"
        )

        lines = result.strip().split('\n')
        if not lines:
            return jsonify({"error": "No GPU detected"}), 500

        # Parse first GPU
        parts = lines[0].strip().split(', ')
        total_mib = int(parts[0])
        used_mib = int(parts[1])
        free_mib = int(parts[2])

        # Convert to GB
        total_gb = round(total_mib / 1024, 1)
        used_gb = round(used_mib / 1024, 1)
        free_gb = round(free_mib / 1024, 1)
        usage_percent = round((used_mib / total_mib) * 100, 1)

        # What a run on THIS card needs free, from the same source the run
        # configures itself by (calculate_training_params): ~18-22 GB peak
        # with gradient checkpointing (every card below 40 GB runs that
        # way), ~30-35 GB without. A card that cannot hold the requirement
        # cannot reach it by freeing memory either; the dialog offers the
        # unloading only where it can (card_sufficient).
        min_required_gb = min_required_vram_gb(total_gb)
        card_sufficient = total_gb >= min_required_gb
        can_train = free_gb >= min_required_gb

        if can_train:
            recommendation = None
        elif card_sufficient:
            recommendation = f"Free {min_required_gb - free_gb:.1f} GB VRAM to start training"
        else:
            recommendation = (f"This card has {total_gb} GB total; "
                               f"the training needs {min_required_gb} GB")

        return jsonify({
            "total_gb": total_gb,
            "used_gb": used_gb,
            "free_gb": free_gb,
            "usage_percent": usage_percent,
            "can_train": can_train,
            "card_sufficient": card_sufficient,
            "min_required_gb": min_required_gb,
            "recommendation": recommendation
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@training_bp.route('/api/training/clear-vram', methods=['POST'])
@require_role(Role.educator)
def clear_vram():
    """
    Unload models from VRAM to free space for training.
    Options in request body:
    - unload_comfyui: bool (default True)
    - unload_llm: bool (default True)
    """
    try:
        data = request.get_json(silent=True) or {}
        unload_comfyui = data.get('unload_comfyui', True)
        unload_llm = data.get('unload_llm', data.get('unload_ollama', True))

        results = {
            "comfyui": None,
            "llm": None,
            "errors": []
        }

        # Unload ComfyUI models via /free endpoint
        if unload_comfyui:
            try:
                # Through the gate, with the card held (services/gpu_gate.free_comfyui).
                from my_app.services.gpu_gate import free_comfyui
                from my_app.services.gpu_lease_client import GpuBusyError
                response = free_comfyui("training: clear VRAM", timeout=30, wait_s=60)
                if response.status_code == 200:
                    results["comfyui"] = "Models unloaded successfully"
                else:
                    results["comfyui"] = f"Warning: Status {response.status_code}"
            except GpuBusyError as e:
                results["errors"].append(f"ComfyUI: the card is held, nothing was unloaded ({e})")
            except requests.exceptions.ConnectionError:
                results["comfyui"] = "ComfyUI not running (OK)"
            except Exception as e:
                results["errors"].append(f"ComfyUI: {str(e)}")

        # The local language models are ComfyUI's since stage 3 of the move
        # (services/llm_client): the /free above took them off the card with
        # everything else ComfyUI held.
        if unload_llm:
            results["llm"] = ("held by ComfyUI, unloaded with its models"
                              if unload_comfyui else
                              "held by ComfyUI; unload ComfyUI's models to free them")

        # Wait a moment for VRAM to actually free
        time.sleep(2)

        # Get new VRAM status
        try:
            result = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=memory.used,memory.free",
                 "--format=csv,noheader,nounits"],
                encoding="utf-8"
            )
            parts = result.strip().split(', ')
            results["new_used_gb"] = round(int(parts[0]) / 1024, 1)
            results["new_free_gb"] = round(int(parts[1]) / 1024, 1)
        except:
            pass

        return jsonify({
            "success": len(results["errors"]) == 0,
            "results": results
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

def _refused(verdict):
    """The answer to material the intake refused: the block message, which
    names the field and the kind of refusal."""
    return jsonify({"error": "safety_blocked", "safety_block": verdict.block()}), 403


class _FileWrapper:
    """What create_project reads from an upload: a name and a stream."""
    def __init__(self, storage):
        self.filename = storage.filename
        self.file = storage.stream


@training_bp.route('/api/training/describe', methods=['POST'])
@require_role(Role.educator)
def describe_images():
    """Take the dropped images and start saying what is on them.

    Returns at once with a token and the file list; the sentences arrive one
    by one and are read back from /describe/<token>. What a model writes here
    is what the trainer learns the images as, so it is shown before a run
    starts rather than written into a file nobody opens.

    The images pass the intake and the sentences the check at the result,
    both at the level resolved here (stage_and_describe). A refused image
    answers 403 with the block message, and none of its handful is kept.
    """
    try:
        if 'images' not in request.files:
            return jsonify({"error": "No images provided"}), 400
        wrapped = [_FileWrapper(f) for f in request.files.getlist('images')]
        token = request.form.get('token') or None
        level = resolve_safety_level()
        return jsonify(training_service.stage_and_describe(wrapped, token=token, level=level))
    except PicturesRefused as e:
        return _refused(e.verdict)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@training_bp.route('/api/training/describe/<token>', methods=['GET'])
@require_role(Role.educator)
def describe_status(token):
    """How far the describing got. 404 once the staged set is gone — swept
    after six hours, or moved into a project by a started run."""
    state = training_service.description_status(token)
    if state is None:
        return jsonify({"error": "unknown or expired"}), 404
    return jsonify(state)


@training_bp.route('/api/training/start', methods=['POST'])
@require_role(Role.educator)
def start_training():
    """Start a run on the images the request brings, or on those staged for
    describing (staging_token) with the sentences as they now stand.

    Project name, trigger words and sentences pass the intake here; the
    images pass it in create_project, before anything of an earlier project
    of the same name is deleted. Both at the level resolved here.
    """
    try:
        level = resolve_safety_level()
        project_name = request.form.get('project_name')
        trigger_word = request.form.get('trigger_word', '')
        staging_token = request.form.get('staging_token') or None

        if not project_name:
            return jsonify({"error": "project_name is required"}), 400

        captions = None
        wrapped_images = []
        if staging_token:
            # The images are already here. What comes with the request are the
            # sentences as they now stand — corrected by hand or not.
            raw = request.form.get('captions')
            try:
                captions = json.loads(raw) if raw else []
            except ValueError:
                return jsonify({"error": "captions must be a JSON list"}), 400
            if not isinstance(captions, list):
                return jsonify({"error": "captions must be a JSON list"}), 400
        else:
            if 'images' not in request.files:
                return jsonify({"error": "No images provided"}), 400
            wrapped_images = [_FileWrapper(f) for f in request.files.getlist('images')]

        verdict = check_intake_texts(
            {"project_name": project_name, "trigger_word": trigger_word}, level=level)
        if not verdict.passed:
            return _refused(verdict)
        for i, caption in enumerate(captions or []):
            verdict = check_intake(caption, level=level, kind="text", field=f"captions[{i}]")
            if not verdict.passed:
                return _refused(verdict)

        # Who trains, and in which course: a participant's course is the
        # session's, an educator names the one they lead (the platform's rule
        # for a course named by the client, `lora_register.session_scope`).
        owner_id = None
        course_id = None
        try:
            from my_app.services.lora_register import session_scope
            course_id, owner_id = session_scope(request.form.get('course_id'))
        except Exception:
            owner_id = None
            course_id = None

        result = training_service.create_project(
            project_name, wrapped_images, trigger_word,
            staging_token=staging_token, captions=captions,
            owner_id=owner_id, course_id=course_id, level=level,
        )
        
        success = training_service.start_training_process(project_name)
        
        if not success:
            return jsonify({"error": "Training could not be started (already running?)"}), 400
            
        return jsonify({"message": "Training started", "details": result})

    except PicturesRefused as e:
        return _refused(e.verdict)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@training_bp.route('/api/training/stop', methods=['POST'])
@require_role(Role.educator)
def stop_training():
    owner = training_service.active_training_owner()
    if owner is not None and not _may_act_for(
        current_user(), [(owner["owner_id"], owner["course_id"])]
    ):
        return _forbidden()
    success = training_service.stop_training()
    return jsonify({"message": "Training stopped", "success": success})

@training_bp.route('/api/training/delete', methods=['POST'])
@require_role(Role.educator)
def delete_project():
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid JSON"}), 400

        project_name = data.get('project_name')
        if not project_name:
            return jsonify({"error": "Project name required"}), 400

        safe_name = _safe_project_name(project_name)
        if not _may_act_for(current_user(), _project_claims(safe_name)):
            return _forbidden()

        # The images go (GDPR); the adapter files in the LoRA folder stay.
        success = training_service.delete_project_files(safe_name)
        if success:
            return jsonify({"message": "Project files deleted successfully"})
        else:
            return jsonify({"error": "Could not delete files (training in progress?)"}), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@training_bp.route('/api/training/loras', methods=['GET'])
def list_loras():
    """What this place has trained, so that it can be used.

    Until this existed, a finished adapter reached image generation only if
    somebody entered it into a configuration file on the server.

    An admin sees every file; every other session what is offered to it
    (`_offered_to_session`), so that a personal training or one of another
    course does not appear outside it.
    """
    try:
        items = training_service.list_trained_loras()
        user = current_user()
        if user is None or user.role != Role.admin:
            items = _offered_to_session(items)
        return jsonify({"loras": items})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@training_bp.route('/api/training/energy-estimate', methods=['GET'])
def energy_estimate():
    """What a run costs, read before anybody starts one.

    `estimate` is null when the card's power limit is unreadable; the page
    then shows nothing rather than an invented number.
    """
    return jsonify({"estimate": training_service.energy_estimate()})


@training_bp.route('/api/training/setup', methods=['GET'])
def training_setup():
    """The settings a run will use, read out of the config a run gets.

    The page states them; stating them from anywhere but the configuration
    itself would mean a number that drifts away from what runs.
    """
    return jsonify({"setup": training_service.training_setup()})


@training_bp.route('/api/training/status', methods=['GET'])
def get_training_status():
    return jsonify(training_service.get_status())

@training_bp.route('/api/training/events')
def training_events():
    """The log and the state of the running training, as server-sent events,
    once a second until it ends.

    The stream holds its request thread for the whole training, and the
    request's teardown, which removes the thread-scoped session of the lab
    database, runs only when the stream ends. The session is removed before
    the stream starts (UCD-615 Stage 1): whatever ran before the view (the
    sign-in gate) leaves no connection held for the length of a training."""
    SessionLocal.remove()

    def event_stream():
        last_log_index = 0
        while True:
            status = training_service.get_status()
            
            # Check for new logs
            logs = status["log_lines"]
            if len(logs) > last_log_index:
                new_lines = logs[last_log_index:]
                last_log_index = len(logs)
                
                # Send log batch
                yield f"event: log\ndata: {json.dumps(new_lines)}\n\n"
            
            # Send status update
            yield f"event: status\ndata: {json.dumps({'is_training': status['is_training'], 'error': status['error']})}\n\n"
            
            if not status["is_training"] and len(logs) == last_log_index:
                yield f"event: done\ndata: {json.dumps({'message': 'Training finished'})}\n\n"
                break
                
            time.sleep(1)

    return Response(stream_with_context(event_stream()), content_type='text/event-stream')
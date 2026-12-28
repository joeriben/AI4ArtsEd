export const en = {
  policyChips: {
    dsgvo_conform: 'The settings hold this installation as DSGVO-conform.',
    dsgvo_preset_not_conform: 'The settings hold the configured provider as not DSGVO-conform.',
    dsgvo_models_flagged: 'The settings warn about a configured model. The settings page names it.',
    dsgvo_unknown: 'The settings hold a provider the model matrix does not know.',
    dsgvoUnread: 'This installation could not be asked.',
    queuePlaceMine: 'Your run is number {n} in the queue.',
    queuePlaceNext: 'A run started now would be number {n} in the queue.',
    queueTimeMine: 'About {time} until your run starts.',
    queueTimeNext: 'About {time} until a run started now would begin.',
    queueTimeUnknown: 'Wait unknown right now: measured time missing or already exceeded for runs ahead.',
    // SUPPLIED WORDING (2026-11-02): the cell's word, verbatim.
    queueUnknown: 'unknown',
    queueUnderMinute: '< 1 min',
    queueUnseen: 'The card cannot be seen right now, so nothing is known about the queue.',
    queueBlockedLora: 'A LoRA training is holding the card.',
    queueBlockedLong: 'The wait is longer than the platform holds a place for.',
    filter: 'Age and content filter in force: {level}.',
    power: 'The graphics card is drawing {watts} W of the {limit} W it may draw. What the machine around it draws cannot be read from here.',
    powerNoLimit: 'The graphics card is drawing {watts} W. What the machine around it draws cannot be read from here.',
    co2: '{grams} g CO₂ per hour at that draw, counted at {factor} g per kWh — the German grid average.',
  },
  status: {
    idle: 'Ready',
    executing: 'Pipeline running...',
    connectionSlow: 'Connection slow, retrying...',
    completed: 'Pipeline completed!',
    error: 'Error occurred'
  },
  phase2: {
    title: 'Prompt Input',
    userInput: 'Your Input',
    yourInput: 'Your Input',
    yourIdea: 'Your Idea: WHAT should this be about?',
    rules: 'Your Rules: HOW should your idea be implemented?',
    yourInstructions: 'Your Instructions',
    what: 'WHAT',
    how: 'HOW',
    inputPlaceholder: 'Your text appears here...',
    metaPrompt: 'Artistic Instruction',
    instruction: 'Instruction',
    transformation: 'Prompt Interception',
    metaPromptPlaceholder: 'Describe the interception...',
    result: 'Result',
    expectedResult: 'Expected Result',
    execute: 'Execute Pipeline',
    executing: 'Running...',
    transforming: 'Prompt Interception running...',
    startTransformation: 'Start Prompt Interception',
    letsGo: 'Ok, let\'s go!',
    modified: 'Modified',
    reset: 'Reset',
    loadingConfig: 'Loading configuration...',
    loadingMetaPrompt: 'Loading meta-prompt...',
    errorLoadingConfig: 'Error loading configuration',
    errorLoadingMetaPrompt: 'Error loading meta-prompt',
    threeForces: '3 Forces Working Together',
    twoForces: 'WHAT + HOW → LLM → Result',
    yourPrompt: 'Your Prompt:',
    writeYourText: 'Write your text...',
    examples: 'Examples',
    estimatedTime: '~12 seconds',
    stage12Time: '~5-10 seconds',
    willAppearAfterExecution: 'Will appear after execution...',
    back: 'Back',
    retry: 'Retry',
    transformedPrompt: 'Intercepted Prompt',
    notYetTransformed: 'Not yet intercepted...',
    transform: 'Intercept',
    reTransform: 'Try again differently',
    startAI: 'AI, process my input',
    aiWorking: 'AI is working...',
    continueToMedia: 'Continue to Image Generation',
    readyForMedia: 'Ready for Image Generation',
    stage1: 'Translation and safety check...',
    stage2: 'Prompt Interception...',
    selectMedia: 'Choose your medium:',
    mediaImage: 'Image',
    mediaAudio: 'Audio',
    mediaVideo: 'Video',
    media3D: '3D',
    comingSoon: 'Coming soon',
    generateMedia: 'Start!'
  },
  phase3: {
    generating: 'Image is being generated...',
    generatingHint: '~30 seconds'
  },
  common: {
    back: 'Back',
    loading: 'Loading...',
    error: 'Error',
    retry: 'Retry',
    cancel: 'Cancel',
    stop: 'Stop',
    stopping: 'Stopping…',
    stopped: 'Stopped.',
    close: 'Close',
    remove: 'Remove',
    checkingSafety: 'Checking...',
    start: 'Start',
    generating: 'Generating...',
    apply: 'Apply'
  },
  // The chips of the language selector: the endonym is the label and stays
  // as it is; what a chip says about the language's place in CLIP and T5 is
  // the description (components/LanguageChipSelector.vue).
  languageChips: {
    description: {
      en: 'CLIP primary training language — strongest encoding',
      de: 'German — well-represented in T5, weak in CLIP',
      ar: 'Arabic — RTL script, limited CLIP training data',
      he: 'Hebrew — RTL script, very limited in CLIP',
      tr: 'Turkish — agglutinative grammar, limited CLIP data',
      ko: 'Korean — Hangul script, moderate T5 coverage',
      uk: 'Ukrainian — Cyrillic, limited CLIP training',
      fr: 'French — well-represented in both CLIP and T5',
      es: 'Spanish — well-represented in both CLIP and T5',
      bg: 'Bulgarian — Cyrillic, very limited CLIP data',
      hsb: 'Upper Sorbian — Slavic minority language in Germany, ~20K speakers',
      dsb: 'Lower Sorbian — Slavic minority language in Brandenburg, ~7K speakers',
      fry: 'West Frisian — Germanic language in the Netherlands, ~500K speakers',
      yo: 'Yoruba — West African language (Nigeria), ~50M speakers',
      sw: 'Swahili — East African lingua franca, ~100M speakers',
      cy: 'Welsh — Celtic language in Wales, ~500K speakers',
      qu: 'Quechua — Indigenous Andean language, ~10M speakers',
      hi: 'Hindi — Indo-Aryan, Devanagari script, ~600M speakers',
      ja: 'Japanese — logographic + syllabic scripts, ~125M speakers',
      zh: 'Chinese — logographic script, ~1.1B speakers',
      'zh-hant': 'Traditional Chinese — logographic script, written in Taiwan, Hong Kong and Macau',
    },
  },
  // The research data export of the settings page (components/SessionExportView.vue).
  sessionExport: {
    retentionNotice: 'Research data retention: {value} (tab “{tab}”). The platform deletes every run at the latest 24 hours after it began. Runs kept as a favourite stay.',
    errorColon: 'Error:',
    perPage: '{n} per page',
    totalSessionsCount: '{n} total sessions',
    notAvailable: 'N/A',
    zipFailed: 'ZIP creation failed: {m}',
    pdfZipFailed: 'PDF ZIP creation failed: {m}',
    entitiesCount: 'Entities ({n})',
    less: 'Less',
    nMore: '+{n} more',
    title: 'Session Data Export',
    intro: 'View and export research data from generated sessions',
    totalSessions: 'Total Sessions',
    devices: 'Devices',
    configs: 'Configs',
    mediaFiles: 'Media Files',
    dateRange: 'Date Range',
    availableDates: 'Available Dates (click to select)',
    device: 'Device',
    allDevices: 'All Devices',
    config: 'Config',
    allConfigs: 'All Configs',
    safetyLevel: 'Safety Level',
    allLevels: 'All Levels',
    source: 'Source',
    allSources: 'All Sources',
    search: 'Search',
    clearFilters: 'Clear Filters',
    loadingSessions: 'Loading sessions...',
    exportZipJson: 'Export Filtered as ZIP (JSON)',
    exportZipPdf: 'Export Filtered as ZIP (PDF)',
    previous: '‹ Previous',
    next: 'Next ›',
    preview: 'Preview',
    timestamp: 'Timestamp',
    stage2Config: 'Stage2-Config',
    mode: 'Mode',
    stage: 'Stage',
    entities: 'Entities',
    media: 'Media',
    sessionId: 'Session ID',
    actions: 'Actions',
    noMedia: 'No Media',
    sourceDirect: 'direct',
    view: 'View',
    json: 'JSON',
    pdf: 'PDF',
    noSessions: 'No sessions found for the selected filters.',
    sessionDetails: 'Session Details',
    loadingDetails: 'Loading session details...',
    metadata: 'Metadata',
    sessionIdColon: 'Session ID:',
    timestampColon: 'Timestamp:',
    configColon: 'Config:',
    deviceColon: 'Device:',
    safetyLevelColon: 'Safety Level:',
    sourceColon: 'Source:',
    comparisonGroupColon: 'Comparison Group:',
    stageColon: 'Stage:',
    videoUnsupported: 'Your browser does not support the video tag.',
    from: 'From',
    to: 'To',
    sessionIdPlaceholder: 'Session ID...',
    noSessionsToDownload: 'No sessions to download',
  },
  generationError: {
    busy: 'The AI is very busy right now. Try again in a moment!',
    offline: 'The AI is not available right now.',
    unknown: 'Something went wrong. Please try again.',
    startAgain: 'Try again.',
    tellLeader: 'Tell the course leader.',
    takeAnother: 'Take another model.',
    causeAborted: 'Run aborted.',
    causeUnreachable: 'Service not reachable.',
    causeNoModel: 'Model not installed.',
    causeQueueFull: 'Queue full.',
    causeBusy: 'Card taken.',
    causeTraining: 'LoRA training active',
    causeWaited: 'Waited too long.',
    causeMemory: 'Card memory taken.',
    causeRateLimited: 'Rate limit at the model provider.',
    causeRepetition: 'Model stopped by the platform for repeating itself.',
    causeNoKey: 'Key for the model provider missing.',
    causeLocalModel: 'Local language model did not answer.',
    trainingLeft: 'About {time} to go.',
    trainingUnknown: 'This will take a while.',
    queueWaitAct: '{n} waiting, about {time}.',
    queueWaitingAct: '{n} waiting.',
    brokeOff: 'Run aborted. The input is not the cause.',
    serviceSilent: 'The image service is not answering. Starting again will not help.',
    notHere: 'This model is not installed on this system. Take another one.',
    noKey: 'This system holds no key for the provider of this model. Starting again will not help.',
    localSilent: 'The language model on this system did not answer.',
    textNotImage: 'The model sent back a text, not a picture. A prompt that reads like a story gets continued as a story. Describe instead what should be seen in the picture.',
    noRunId: 'Error: no run_id received',
    withMessage: 'Error: {msg}',
    withStatus: 'Something went wrong ({status}). Tell the course leader if it happens again.'
  },
  // What the ring in the corner of a field says when the perspective wrote
  // nothing (composables/useLabRun.ts, perspectiveFailureText); a refusal has
  // the safety check's own sentence instead.
  perspective: {
    failed: 'Nothing came back from the perspective ({status}).',
    empty: 'The perspective came back with nothing to write.'
  },
  gallery: {
    title: 'Favorites',  // no "My": the Mine/All switch already says it
    empty: 'No favorites yet',
    favorite: 'Keep',
    unfavorite: 'Remove from favorites',
    share: 'Share with course',
    unshare: 'Stop sharing',
    openRun: 'Open in its instrument',
    viewMine: 'My kept favorites',
    viewAll: 'Shared course favorites',
    mine: 'Mine',
    all: 'All'
  },
  mediaOutput: {
    download: 'Download',
    model3dReady: '3D model generated',
    model3dInteractive: 'Rotate and zoom the 3D model with touch or mouse',
    downloadGlb: 'Download 3D Model (GLB)',
    print: 'Print',
    analyze: 'Image Analysis',
    analyzing: 'Analyzing...',
    generatedImage: 'Generated image',
    loadingImage: 'Loading image...',
    imageLoadFailed: 'The browser could not load the image: {cause}',
    imageUnreadable: 'The browser cannot display the loaded file as an image.',
    mediaCreated: 'Media file created',
    analysisTitle: 'Image Analysis',
    close: 'Close',
    saveSoon: 'Save (Coming Soon)',
    trashyReflection: 'Talk about:',
    saveComingSoon: 'Save feature coming soon!',
    fullscreen: 'Fullscreen',
    downloadFailed: 'Download failed. Please try again.',
    noImageId: 'Error: cannot determine the image ID',
    analysisFailedWith: 'Image analysis failed: {msg}',
  },
  settings: {
    authIncorrectPassword: 'Incorrect password',
    authError: 'Authentication error',
    authPlaceRefused: 'The settings need a sign-in as a course leader or an admin.',
    authSignInEnded: 'The sign-in of this browser has ended. Sign in again to open the settings.',
    // 403 `published_password` of /api/settings/auth (2026-11-15).
    authPublishedPassword: 'This password stands in the published code of the platform and opens nothing. On the server, devserver/scripts/set_admin_account.py sets a new one.',
    // 503 `settings_password_not_set`: settings_password.key is missing; only
    // a signed-in course leader meets this dialog then (2026-11-15).
    authNotSet: 'The settings password is not set. On the server, devserver/scripts/set_admin_account.py sets it. An admin who is signed in opens the settings without it.',
    // 403 after 100 wrong entries in a row (devserver/my_app/lab/passwords.py,
    // MAX_FAILED_ATTEMPTS); the right password opens nothing either.
    authDisabled: 'After 100 wrong entries in a row the settings password is locked. On the server, devserver/scripts/set_admin_account.py sets it anew.',
    // 403 for the right settings password where the password rules refuse it
    // (shorter than 15 characters, or on the list of breached passwords;
    // devserver/my_app/routes/settings_routes.py). The script names the reason.
    authOutdated: 'The password rules refuse this settings password. On the server, devserver/scripts/set_admin_account.py sets a new one.',
    authRequired: 'Authentication Required',
    authPrompt: 'Please enter the password to access settings:',
    passwordPlaceholder: 'Enter password...',
    authenticate: 'Sign In',
    authenticating: 'Authenticating...',
    // Admin page
    title: 'Administration',
    tabs: {
      export: 'Research Data',
      config: 'Configuration',
      demos: 'Minigame Demo',
      matrix: 'Model Matrix',
      status: 'Backend Status',
      api: 'API Management',
      knowledge: 'Knowledge Library',
      loras: 'LoRAs',
      // The admin's tabs (2026-11-22), named by the project lead: the date
      // requests of the course leaders (components/SchedulingTab.vue) and
      // their accounts (components/MemberManagementTab.vue).
      scheduling: 'Scheduling',
      members: 'Member management',
      feedback: 'Reports',
    },
    // The LoRA register (issue #70, 2026-09-21): which adapter files the
    // platform offers, to whom, with which trigger word. Which models run an
    // adapter is read from the adapter file (2026-09-22) and shown, not set.
    loras: {
      title: 'LoRA register',
      help: 'The register names the adapter files the platform offers, to whom, and with which trigger word in front of the prompt. Which models carry an adapter is read from the adapter file itself. Only what stands here is offered.',
      file: 'File',
      name: 'Name',
      trigger: 'Trigger',
      models: 'Models',
      baseMissing: 'The file names no model.',
      baseAbsent: 'No file to read a model from.',
      baseUnmatched: 'The file names {base}. No model here runs it.',
      owner: 'Owner',
      category: 'Category',
      categoryNone: 'none',
      release: 'Release',
      releasePlatform: 'platform',
      releaseCourse: 'course',
      releaseNone: 'none',
      present: 'file present',
      missing: 'file absent from the LoRA folder',
      save: 'Save',
      remove: 'Remove',
      removeConfirm: 'Take “{name}” out of the register? The file stays in the folder.',
      unregistered: 'Unregistered files',
      register: 'Register',
      empty: 'no row yet',
      loadFailed: 'The register could not be read: {cause}',
      saveFailed: 'Not saved: {cause}',
    },
    loading: 'Loading settings...',
    presets: {
      title: 'Model Presets',
      help: 'Use the **Model Matrix** tab to see all available presets and apply them with one click.',
      openMatrix: 'Open Model Matrix'
    },
    testingTools: {
      title: 'Testing Tools for Educators',
      help: 'Test and explore the pedagogical minigames and animations before using them with learners.',
      openPreview: 'Open Minigame Preview',
      pixelEditor: 'Pixel Template Editor',
      includes: 'Includes: Pixel Animation, Iceberg Melting, Forest Game, Rare Earths'
    },
    general: {
      title: 'General Configuration',
      uiMode: 'UI Mode',
      uiModeHelp: 'Effects of the mode:',
      uiModeEffectLength: 'Length of the intercepted prompt: easy 100 words, medium 200, expert 300.',
      uiModeEffectStructure: 'Information on screen: easy hides the technical readouts, expert shows model, seed and parameters.',
      uiModeEffectStyle: 'Style of the image comments.',
      uiModeNotSafety: 'This is not a filter setting. What is checked and blocked is decided by the safety level below.',
      easy: 'Easy',
      medium: 'Medium',
      expert: 'Expert',
      safetyLevel: 'Safety Level',
      defaultLanguage: 'Default Language',
      germanDe: 'German (de)',
      englishEn: 'English (en)',
      arabicAr: 'Arabic (ar)',
      bulgarianBg: 'Bulgarian (bg)',
      hebrewHe: 'Hebrew (he)',
      turkishTr: 'Turkish (tr)',
      koreanKo: 'Korean (ko)',
      ukrainianUk: 'Ukrainian (uk)',
      frenchFr: 'French (fr)',
      spanishEs: 'Spanish (es)',
      traditionalChineseZhHant: 'Traditional Chinese (zh-hant)',
      researchRetention: 'Research data retention',
      retention24h: 'max. 24 h',
      retentionPermanent: 'permanent (manual deletion)',
      researchRetentionHelp: 'max. 24 h: The platform deletes every run at the latest 24 hours after it began. Runs kept as a favourite stay.',
    },
    safety: {
      kidsTitle: 'Children',
      kidsDesc: 'All filters active: §86a, GDPR, strict child-appropriate content protection (no horror imagery, no depicted violence, no nudity), VLM image check',
      youthTitle: 'Youth',
      youthDesc: 'All filters active: §86a, GDPR, age-appropriate content protection for older adolescents (graphic violence, gore, nudity, hate, self-harm and terrorism blocked; non-graphic horror imagery allowed), VLM image check',
      adultTitle: 'Adults',
      adultDesc: '§86a + DSGVO active. No youth protection, no VLM image check.',
      researchTitle: 'Research Mode',
      researchDesc: 'NO safety filters active. Only permitted for use by research institutions in the context of scientific research projects.'
    },
    safetyModels: {
      title: 'Local Safety Model',
      help: 'Checks of prompts, images and person names run on this machine.',
      safetyModel: 'Safety Model',
      safetyModelHelp: 'The classifier these checks ask. Generated code that the filter flags is judged by the translation model instead.'
    },
    dsgvo: {
      title: 'DSGVO Warning',
      notCompliant: 'The following models are **NOT DSGVO-compliant** (data processed outside EU):',
      notRecorded: 'Nothing is recorded about the services these roles reach, in either direction:',
      compliantHint: 'Recorded as DSGVO-compliant:'
    },
    matrix: {
      title: 'Model Selection Matrix',
      help: 'Click a column header to apply that preset. Vision models always run locally.',
      editHelp: 'Editing the recommendations. Write each model as its provider names it, e.g.',
      editHelpTail: 'Cells left empty are dropped from the preset.',
      applicationArea: 'Application Area',
      lastUserSetting: 'Last user setting',
      restoreUserTitle: 'Put your own setting back into force, row by row',
      noUserRecord: 'Nothing recorded yet',
      userSettingRestored: 'Your own setting is back in force',
      restoreFailed: 'Could not put your own setting back',
      restoreFailedWith: 'Could not put your own setting back: {error}',
      fallback: 'as fallback',
      fallbackTitle: 'May answer for another provider when a call fails, as long as the recorded data-protection status matches',
      local: 'Local',
      applyLocalTitle: 'Click to use local models only',
      applyCloudTitle: 'Click to use {provider} for LLM tasks',
      editingNoApply: 'Editing — column presets cannot be applied right now',
      // Title of a column (or of the column of the user's own setting) that sets
      // a role to a local model not installed on this machine; the column is
      // then not applied. Inline rubric naming the models. {models}: the model
      // names, comma-separated.
      notInstalledTitle: 'Missing local models: {models}',
      autoLocal: 'auto (local)',
      localOnly: 'LOCAL',
      defaultBadge: 'DEFAULT',
      defaultBadgeTitle: 'Running on the platform default — not explicitly set. Pick a model above to configure it.',
      dsgvo: {
        yes: 'DSGVO',
        no: 'NOT DSGVO',
        none: 'NO RECORD',
        noneWord: 'no record',
        noneTitle: 'Nothing is recorded about this service, in either direction.',
        setYesTitle: 'Record as DSGVO compliant. Click again to record nothing.',
        setNoTitle: 'Record as NOT DSGVO compliant. Click again to record nothing.',
        setNoShort: 'NOT',
        notePlaceholder: 'On what grounds? (required)',
        noteMissing: 'A recorded DSGVO status needs a reason: {columns}'
      },
      legend: {
        selection: 'Current selection',
        dsgvo: 'DSGVO compliant',
        notDsgvo: 'NOT DSGVO',
        noRecord: 'Nothing recorded',
        vision: 'Vision (always local)'
      },
      visionTerm: 'Vision models',
      visionNote: 'always run locally. They work with any LLM provider.',
      edit: 'Edit models',
      reset: 'Reset to our recommendations',
      resetConfirm: 'Reset every model in this matrix to our recommendations? Your own entries in the matrix will be overwritten.',
      save: 'Save',
      cancel: 'Cancel',
      saved: 'Models saved',
      saveFailed: 'Save failed',
      saveFailedWith: 'Save failed: {error}',
      resetDone: 'Our recommendations are back.',
      resetFailed: 'Reset failed',
      resetFailedWith: 'Reset failed: {error}'
    },
    models: {
      title: 'Model Configuration',
      help: 'Enter a model by the path its provider publishes. The list under the field holds the models of every provider with an API key and the local ones, for image analysis the local ones alone, and narrows to what is typed; the line below names the provider the model goes through.',
      // Under a role field whose value no provider of this installation carries.
      noRoute: 'No provider of this installation carries this path.',
      noKey: 'No API key for {provider}.',
      // Under a role field, and in a cell of the model matrix: the provider's
      // live model list for the stored key does not hold the path.
      notListed: 'Missing from {provider}\'s model list for the stored API key.',
      // Above the role fields: a provider's live model list did not arrive;
      // {reason} is the technical cause, verbatim.
      listFailed: 'Model list of {provider} unavailable: {reason}',
      // Under a role field whose value is a local model that is not installed on
      // this machine (from the settings file or config.py; a save does not set one).
      notInstalled: 'This local model is missing on this machine.',
      // Under every role field: the model the active matrix column names for the
      // role ({preset}: the column's label, {model}: the model's own path).
      recommendedInPreset: 'Recommended in {preset}: {model}.',
      // Under image analysis (always local, independent of the active external
      // provider column; UCD-658).
      recommendedLocal: 'Recommended (local): {model}.',
      // Under image analysis when a saved configuration still holds an external
      // provider id.
      localOnlyWarning: 'Image analysis runs locally on this machine only; external providers are not allowed here.',
      // Under every language role field (not image analysis): the reasoning level
      // a role may carry after its model id, separated by one space (#131).
      effortSyntax: 'Optional reasoning level after a space (low, medium, high, xhigh, max, none).',
      matrixAdvised: 'Use of Model Matrix is advised. However, you may configure your settings here freely.',
      localModelsAvailable: '{count} local models available (type or select from dropdown)',
      stage1Text: 'Translation — written prompt',
      stage2Interception: 'Prompt Interception',
      stage2Optimization: 'Media adaption',
      stage3: 'Translation — final prompt; verdict on flagged code',
      chatHelper: 'Help',
      persona: 'Challenge',
      resona: 'Workshop companion',
      imageAnalysis: 'Image analysis',
      coding: 'Code generation',
      knowledgeProcessing: 'Knowledge processing',
      roleColumn: 'Role',
      modelColumn: 'Model'
    },
    capabilities: {
      image: 'Image',
      sound: 'Sound',
      video: 'Video',
      three_d: '3D',
      coding: 'Code',
      thinking: 'Inference',
      tools: 'Tools',
      imageHelp: 'This role hands the model the picture itself. Without it the answer comes from a description the local vision model wrote, so anything the description leaves out cannot be asked about.',
      soundHelp: 'This role would hand the model audio to listen to. No role does today — the platform produces sound, no model reads it back.',
      videoHelp: 'This role would hand the model video to watch. No role does today.',
      three_dHelp: 'This role would hand the model geometry to inspect. No role does today.',
      codingHelp: 'This role writes program code that runs in the browser. The check asks for one small function and tests whether what comes back parses as code — a low bar, and it says nothing about how good the code is.',
      thinkingHelp: 'This role wants the model’s inference process, not only the answer it ends at. The check asks a question and looks for an inference channel in the reply. Missing here means none arrives that the platform could show — nothing asks a model to produce one, so it is not a statement about how the model works.',
      toolsHelp: 'This role hands the model the platform functions it may call. Without them the mode only talks about what it would do.',
      imageColumn: 'Whether the picture itself can be handed to the model in this row.',
      soundColumn: 'Whether audio can be handed over. No role asks for it: the platform produces sound, no model listens back.',
      videoColumn: 'Whether video can be handed over. No role asks for it yet.',
      three_dColumn: 'Whether geometry can be handed over. No role asks for it yet.',
      codingColumn: 'Whether the model returns usable program code.',
      thinkingColumn: 'Whether the inference process arrives beside the answer, in a form the platform can show.',
      toolsColumn: 'Whether the model can be given platform functions to call.',
      notPossible: 'not possible',
      columnCaption: 'Requirements of the role',
      loadFailed: 'The requirement columns could not be loaded, so they are empty here — that is not the same as a role needing nothing.',
      checkFailed: 'The check could not be run: {reason}',
      imageFixed: 'The IONOS connection drops the image before the request is built, so no model reached through it can be handed one.',
      toolsFixed: 'The local backend accepts a tool definition and ignores it, so a local model never gets the chance to use one.',
      check: 'Check',
      checking: '…',
      needed: 'needed',
      missing: 'MISSING',
      unchecked: 'not checked',
      noModel: 'no model',
      unsaved: 'The field was edited. The slots describe the saved model — save to check the new one.',
      verdictCannot: '{model} cannot: {evidence}',
      verdictUnclear: '{model}: no clear answer, nothing recorded. {evidence}',
      verdictUnreachable: '{model} could not be asked: {evidence}'
    },
    api: {
      title: 'API Configuration',
      llmProvider: 'LLM Provider',
      localFramework: 'Local LLM framework',
      externalProvider: 'External LLM Provider',
      cloudProvider: 'Cloud LLM provider - requires API key',
      providerNone: 'None (local only)',
      storedIn: 'Stored in',
      currentKey: 'Current',
      keyOf: '{provider} API key',
    },
    save: {
      saveApply: 'Save & Apply',
      saving: 'Saving...',
      applying: 'Applying...',
      success: 'Settings saved and applied',
      presetApplied: 'Applied preset: {preset}'
    },
    backendStatus: {
      vram: 'VRAM:',
      vramFreeOfTotal: '{free} GB free / {total} GB total',
      ago: {
        seconds: '{n}s ago',
        minutes: '{n}m ago',
        hours: '{n}h ago',
        days: '{n}d ago',
      },
      loading: 'Checking backend status...',
      refresh: 'Refresh',
      refreshing: 'Refreshing...',
      localInfrastructure: 'Local Infrastructure',
      cloudApis: 'Cloud APIs',
      outputConfigs: 'Output Configs by Backend',
      reachable: 'Reachable',
      executorPool: 'Executor Pool',
      node: 'Node',
      architecture: 'Architecture',
      versionMismatch: 'Version mismatch',
      gpuQueue: 'Card queue',
      queueBusy: 'IN USE',
      queueIdle: 'FREE',
      queueRunning: 'RUNNING',
      queueRemaining: '{time} left',
      queueStartsIn: 'starts in {time}',
      queuePassedOver: 'passed over {n}x',
      queueNothing: 'Nothing is waiting for the card.',
      queueUnreachable: 'NO ANSWER',
      queueNoAnswer: 'The card cannot be reached right now, so what is waiting for it is not known.',
      queueApproaching: 'One more on the way, still in translation or the safety check. | {n} more on the way, still in translation or the safety check.',
      unreachable: 'Unreachable',
      available: 'Available',
      unavailable: 'Unavailable',
      configured: 'Configured',
      notConfigured: 'Not Configured',
      gpuService: 'GPU Service',
      subBackend: 'Sub-Backend',
      status: 'Status',
      comfyui: 'ComfyUI',
      localLlm: 'Local LLM',
      gpuHardware: 'GPU Hardware',
      notDetected: 'Not detected',
      showModels: 'Show models',
      hideModels: 'Hide models',
      provider: 'Provider',
      keyStatus: 'API Key',
      dsgvoLabel: 'DSGVO',
      region: 'Region',
      dsgvoCompliant: 'Compliant',
      dsgvoNotCompliant: 'Not Compliant',
      dsgvoNoRecord: 'No record',
      configsAvailable: '{available} of {total} configs available',
      hidden: 'hidden',
      model: 'Model',
      loadedModels: 'Loaded Models',
      foreignProcesses: 'Other GPU Processes',
      noModelsLoaded: 'No models currently loaded',
      vramUsage: 'VRAM',
      inUse: 'In Use',
      idle: 'Idle',
      lastUsed: 'Last Used',
      command: 'Command',
      foreignVram: 'External VRAM usage',
      showLoadedModels: 'Show loaded models',
      hideLoadedModels: 'Hide loaded models',
      showProcesses: 'Show processes',
      hideProcesses: 'Hide processes',
      ownModels: 'Own Models',
      pid: 'PID',
    },
    apiManagement: {
      dsgvo: 'DSGVO',
      period: {
        today: 'Today',
        week: 'Week',
        month: 'Month',
        year: 'Year',
        all: 'All',
      },
      loading: 'Loading API usage data...',
      refresh: 'Refresh',
      refreshing: 'Refreshing...',
      activeProvider: 'Active Cloud Provider',
      noProvider: 'No cloud provider configured (local only)',
      currentSpend: 'Current Spend',
      budgetLimit: 'Budget Limit',
      remaining: 'Remaining',
      unlimited: 'Unlimited',
      resetDate: 'Budget Reset',
      rateLimit: 'Rate Limit',
      billingError: 'Could not fetch billing data',
      // The two parts of a provider's block (WO-2026-09-26-P).
      installationHead: 'Installation',
      accountHead: 'Account (all keys)',
      notReported: 'Not reported by the provider',
      localUsage: 'Local Usage Tracking',
      noUsageData: 'No usage data recorded yet. Data will appear after cloud API calls.',
      calls: 'Calls',
      inputTokens: 'Input Tokens',
      outputTokens: 'Output Tokens',
      estCost: 'Est. Cost',
      byModel: 'By Model',
      byStage: 'By Role',
      stage: 'Role',
      roleGeneration: 'Media generation',
      model: 'Model',
      from: 'From',
      to: 'To',
      providerStatus: 'Provider Status',
      provider: 'Provider',
      apiKey: 'API Key',
      credits: 'Credits',
      region: 'Region',
      configured: 'Configured',
      notConfigured: 'Not Configured',
      modelAssignments: 'Model Assignments',
      function: 'Function',
    },
    knowledge: {
      areas: {
        title: 'Knowledge areas',
        help: 'Group your documents into areas — a box per topic you can add to and drag documents into. Add an optional note for each area (a hint for the agent: why these texts were uploaded, why this area exists). Pick an area to upload into it and see its documents.',
        docCountRatio: '{published}/{total} docs',
        docCountZero: 'no docs',
        fixed: 'fixed',
        unescoName: 'UNESCO — value alignment',
        unescoHint: 'The fixed UNESCO-oriented corpus. Read-only: it ships with the platform and cannot be edited or uploaded into.',
        addChip: '+ New',
        newName: 'Area name',
        newKommentar: 'Note for the agent (optional)',
        create: 'Create',
        creating: 'Creating…',
        cancel: 'Cancel',
        edit: 'Edit',
        editName: 'Name',
        editKommentar: 'Note for the agent (optional)',
        save: 'OK',
        saving: 'Saving…',
        delete: 'Delete',
        confirmDelete: 'Delete area "{name}"?',
        deleteBlocked: 'This area still has documents. Move or remove them first.',
        selectHint: 'Select an area above to upload documents into it and see its inventory.',
        kommentarLabel: 'Note for the agent',
        kommentarEmpty: 'No note yet — add one to tell the agent why this area exists.',
        kommentarPlaceholder: 'Purpose of this area',
        panelDocsTitle: 'Documents in this area',
        panelDocsNone: 'No documents in this area yet. Drop files below to add some.',
        panelDocsNoneFixed: 'This fixed corpus has no indexed documents. Run a reindex if the library files are present but missing here.',
        unescoReadonly: 'The UNESCO corpus is read-only — you can view a profile, but not change or upload.'
      },
      dropzone: {
        label: 'Drop documents here, or click to choose',
        hint: 'PDF, DOCX or Markdown — dropped files are uploaded into this area',
        hinweisLabel: 'Note for these documents (optional)',
        hinweisPlaceholder: 'A hint for the agent about the files you are adding now',
        uploading: 'Uploading…',
        pickArea: 'Pick an area first (or create one) to upload into it.'
      },
      jobs: {
        title: 'Ingest jobs',
        none: 'No ingest jobs in this session.',
        showLog: 'Show log',
        hideLog: 'Hide log',
        cancel: 'Cancel',
        cancelling: 'Cancelling…',
        state: {
          queued: 'Queued',
          running: 'Running',
          done: 'Done',
          error: 'Error',
          cancelled: 'Cancelled'
        }
      },
      items: {
        title: 'Tier-O inventory',
        refresh: 'Refresh',
        none: 'No operator documents yet. Upload one above, or run a reindex if you added files manually.',
        colStatus: 'Status',
        colTitle: 'Title',
        colYear: 'Year',
        colAnalyzed: 'Analyzed',
        colLicense: 'License',
        colChunks: 'Chunks',
        colActions: 'Actions',
        card: 'Profile',
        publish: 'Publish',
        unpublish: 'Unpublish',
        move: 'Move to…',
        moving: 'Moving…',
        moveNoArea: 'No area',
        delete: 'Delete',
        confirmDelete: 'Delete "{title}" and its original? This cannot be undone.',
        readonlyHint: 'Fixed document — read-only. You can view its profile, but not edit, publish, move, or delete it.',
        reanalyze: 'Re-analyze',
        reanalyzing: 'Re-analyzing…',
        reanalyzeHint: 'Re-run analysis from the stored source with the current model, without re-uploading. A document whose checks and review pass is published, unless it awaits its first release or was set to draft by hand; otherwise it is a draft.',
        reanalyzeAll: 'Re-analyze all in this area',
        reanalyzeAllRunning: 'Re-analyzing…',
        confirmReanalyzeAll: 'Re-analyze all {count} document(s) in this area with the current model? A document whose checks and review pass is published, unless it awaits its first release or was set to draft by hand.',
        neverAnalyzed: 'never analyzed',
        neverAnalyzedHint: 'This document predates analysis-provenance tracking — re-analyze it to record when, in what language, and with which model it was processed.'
      },
      // The two reasons behind a document's status, as the analysis recorded
      // them: the label of the checks and the label of the review. Inline
      // rubrics (the template adds the colon); the value after them is the
      // backend's label ("passed", "failed: lists (1 of 15 …)").
      gate: {
        checksLabel: 'Checks',
        reviewLabel: 'Review',
        reasonLabel: 'Draft reason',
        reason: {
          checks: 'Check failure',
          review: 'Review findings',
          no_review: 'No review',
          release: 'Pending release',
          operator: 'Operator decision'
        }
      },
      card: {
        title: 'Edit profile',
        titleReadonly: 'Profile',
        help: 'The profile is the German positioning digest of the document (self-claim, reference documents and stance, applicability). Edit the Markdown under the ## PROFIL heading. Saving reindexes.',
        helpReadonly: 'The profile of this fixed document (a positioning digest). Read-only — it ships with the platform and cannot be edited here.',
        emptyProfile: 'This document has no profile text.',
        save: 'Save profile',
        saving: 'Saving…',
        saved: 'Profile saved and reindexed.'
      },
      meta: {
        titel: 'Title',
        autor: 'Author(s)',
        jahr: 'Year',
        quelle: 'Source',
        lizenz: 'License',
        lizenzGroupCc: 'Creative Commons',
        lizenzGroupOther: 'No open license',
        lizenzReserved: 'All rights reserved',
        lizenzPublicDomain: 'Public domain',
        lizenzNone: 'No license statement',
        lizenzOtherOption: 'Other license…',
        lizenzOtherPlaceholder: 'e.g. CC BY-SA 3.0 DE',
        lizenzRequired: 'The license must not be empty.',
        lizenzOptionsMissing: 'The server sent no list of licenses. Restart the backend.',
        edit: 'Edit bibliographic details',
        help: 'The title/author/year/source/license of this document. These are identified automatically at upload and may be wrong — correct them here. Saving reindexes.',
        autorPlaceholder: 'e.g. Surname, F. — or several, comma-separated',
        jahrPlaceholder: 'e.g. 2024',
        quellePlaceholder: 'Journal, book or publisher (with volume/pages if any)',
        titelRequired: 'The title must not be empty.',
        save: 'Save details',
        saving: 'Saving…',
        saved: 'Bibliographic details saved and reindexed.',
        sprache: 'Source language',
        analyzedAt: 'Analyzed',
        analysisLang: 'Analysis language',
        analysisModel: 'Analysis model',
        neverAnalyzed: 'never analyzed with provenance'
      },
      wissen: {
        title: 'Condensed knowledge',
        help: 'The condensed knowledge sections (## WISSEN) — the argument and specifics distilled from the document. Read-only here; this is what the agent actually retrieves.',
        empty: 'No condensed sections in this document yet.'
      },
      reindex: {
        button: 'Reindex',
        running: 'Reindexing…',
        done: 'Index rebuilt.'
      },
      export: {
        button: 'Export .md',
        running: 'Exporting…'
      }
    }
  },
  pipeline: {
    yourInput: 'Your input',
    result: 'Result',
    generatedMedia: 'Generated image'
  },
  landing: {
    subtitlePrefix: 'Pedagogical-artistic experimentation platform of the',
    subtitleSuffix: 'for the explorative use of generative artificial intelligence in cultural-aesthetic media education',
    research: '',
    features: {
      together: {
        title: 'Together',
        description: 'Planning a workshop, holding it, looking back at it'
      },
      contesting: {
        title: 'Challenge',
        description: 'Challenging and sharpening ideas'
      },
      flow: {
        title: 'Flow',
        description: 'Bringing ideas together on one surface and working on them'
      },
      latentLab: {
        title: 'Latent Lab',
        description: 'Making the workings of generative AI reachable'
      },
      canvas: {
        title: 'Canvas',
        description: 'Composing AI building blocks freely — with branches and loops'
      }
    }
  },
  keptPerspectives: {
    errRead: 'Could not read what you saved.',
    errKeep: 'Could not save it.',
    errSave: 'Could not save the change.',
    errRemove: 'Could not delete it.',
  },

  presetOverlay: {
    title: 'Choose Perspective',
    close: 'Close',
    drawsHint: 'Every run draws a new stance.',
    mineDrop: 'delete this perspective',
    mineDropConfirm: 'Delete "{name}"? Its earlier wordings go with it, and this cannot be undone.'
  },
  audioRecord: {
    clickHere: 'Click here',
    toRecord: 'to record',
    stop: 'Click again to stop',
    preparing: 'preparing the recording…',
    upTo: 'up to {max}'
  },
  // The one mark that brings something in (components/IntakePlus.vue). Shared
  // by every surface that talks, so the gesture is learned once.
  intake: {
    plus: 'Bring something in',
    upload: 'Upload',
    camera: 'Camera',
    audio: 'Speak',
    text: 'Text'
  },

  imageUpload: {
    clickHere: 'Click here',
    orDragImage: 'or drag an image here',
    formatHint: 'PNG, JPG, WEBP (max 10MB)',
    invalidFormat: 'Invalid file format. Only PNG, JPG, and WEBP allowed.',
    fileTooLarge: 'File too large. Maximum: {max}MB',
    uploadFailed: 'Upload failed',
    heldBack: 'This picture was held back.',
    checkUnavailable: 'The check is unavailable right now. Try again in a moment.',
    infoOriginal: 'Original:',
    infoSize: 'Size:'
  },
  sketchCanvas: {
    drawHere: 'Draw your sketch here',
    pen: 'Pen',
    eraser: 'Eraser',
    undo: 'Undo',
    clear: 'Clear',
    done: 'Done',
    brushSmall: 'Small',
    brushMedium: 'Medium',
    brushLarge: 'Large'
  },
  promptExamples: {
    label: 'Example prompts',
    longPromptsGroup: 'Long prompts (> 77 tokens)',
    shortContrastGroup: 'Short-text counter-probe (< 77 tokens · T5 expansion)',
    // The ready-made prompts shared across instruments, read through
    // `lib/promptPresets.ts`. THEY ARE PROMPTS: they go to a model word for
    // word, so a label or prose pass leaves them alone.
    presets: {
      house: 'A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
      house_short: 'A house',
      schoolyard: 'A schoolyard with a table-tennis table, bicycles and benches in front of a school building.',
      biodiversity: 'Biodiversity',
      meal: 'A family at dinner',
      teaching: 'Teachers in a classroom',
      craft_heritage: 'A traditional Tezhip, meticulously handcrafted by a true master, featuring geometrical, symmetrical Islamic patterns and stylized floral motifs, also patterns resembling minarets and clouds, using a palette of gold, blue, reddish and yellow colors',
      lang_count_color: 'Three green bicycles stand in front of a yellow brick wall.',
      lang_spatial_stack: 'A small red ball lies under a glass table next to a blue chair.',
      lang_role_reversal: 'A small mouse chases a large cat across a paved courtyard.',
      lang_negation_container: 'An open backpack lies beside an empty water glass on a wooden bench.',
      sign_text: 'A sign on a station platform that spells \'Platform 3\'',
      binding_scene: 'Two red containers stand to the left of three blue trucks in a freight yard.',
      long_scene: 'In front of a train station two buses stop at a platform with a timetable and a bench. Passengers with bags and backpacks wait on the pavement outside a kiosk. Beside the tracks three workers in safety vests work at a construction site with barriers and an excavator. Across the street apartment blocks with shops on the ground floor stand behind cars along the kerb. Behind the building a crane lifts a concrete panel over a flat roof. Beside the exit stands a yellow ladder next to a delivery van.',
      long_workshop: 'Inside a bright school workshop long wooden tables stand beside tall metal shelves with boxes of screws, rulers and rolls of wire. Near the window two teenagers in blue aprons measure plywood boards with a carpenter square and a pencil. In the middle of the room a drill press and a band saw stand on grey rubber mats next to a red toolbox. Along the back wall bicycles hang on hooks above stacked plastic crates. On a small table in the far corner stands a round orange wall clock beside a green watering can and three empty glass jars.',
      long_courtyard_sign: 'In a wide courtyard between brick buildings wooden benches stand under tall plane trees beside paved paths and bicycle racks. Near the entrance gate people carry canvas bags past a glass noticeboard and a stone drinking fountain. Under a covered walkway stacked folding chairs lean against white pillars next to potted ferns and a table-tennis table. Across the courtyard a brick archway leads toward a small garden shed with terracotta pots on low steps. Directly above the wooden door hangs a white metal sign that spells \'Botanical Lab\' in dark blue letters.',
      tokenizer_everyday: 'On Tuesday at 14:30 twenty-seven teenagers meet in the schoolyard in front of the music room.',
      video_motion: 'A train pulls into a station platform, brakes to a stop and opens its doors.',
      sound_scene: 'At a supermarket checkout a conveyor belt hums while a barcode scanner beeps three times.',
    },
  },
  mediaInput: {
    choosePreset: 'Choose Perspective',
    translateToEnglish: 'Translate to English',
    // What the ring in the head of a field says while the field waits for
    // its translation (title and spoken name of the sign).
    runTranslate: 'Translation into English',
    copy: 'Copy',
    paste: 'Paste',
    delete: 'Delete',
    loading: 'Loading...',
    contentBlocked: 'Content blocked',
    bothClipEncodersReadTheCaption: 'Both CLIP encoders read the caption, T5-XXL reads the long form',
    queueAhead: '{count} generation ahead of you | {count} generations ahead of you',
    deviceBusy: 'Wait until your {medium} is done',
    deviceBusyPlain: 'Wait for this run to finish',
    cancelPrevious: 'Cancel previous generation',
    generationCancelled: 'Generation cancelled.',
    yourInputLabel: 'Your Input',
    yourInputPlaceholder: 'Describe your idea...',
    // ONE hint over every FREE prompt field of the Latent Lab: a field where a
    // participant says what is to be made, in their own words. It stands over
    // the entry prompt of an instrument and NOT over an operand of one: a
    // concept to be composed, a contrast pair, a negative prompt, a trigger
    // word, a prescribed step.
    // Its three ways in are the three the field really offers, the picture
    // included (`composables/usePictureTemplate.ts`).
    freePromptPlaceholder: 'Choose an example prompt, write your own prompt, or drag a picture onto this area (it is converted into a verbal image description).'
  },
  nav: {
    about: 'About',
    impressum: 'Imprint',
    privacy: 'Privacy',
    docs: 'Documentation',
    language: 'Switch language',
    voiceOn: 'Let this platform speak',
    voiceOff: 'Turn the voice off',
    background: 'Background tone',
    settings: 'Settings',
    // The title of the gear while date requests wait for the admin; the
    // gear shows the number (App.vue, 2026-11-22).
    settingsWithRequests: 'Settings: {n} date request | Settings: {n} date requests',
    canvas: 'Canvas Workflow',
    // The sign-in field of the header (components/SignInField.vue,
    // 2026-11-14). It names the course a leader works in, the own use, or a
    // place, never a person: the header is on the projector in a course.
    // `ownUse` is an account's own container beside its courses, decided
    // 2026-10-31; its German name is fixed as „Eigene Nutzung“. {cause} is
    // the cause as the server or the network gave it.
    signIn: {
      title: 'Sign-in',
      ownUse: 'Own use',
      placeInCourse: 'Place {n} in course “{course}”',
      coursesFailed: 'The courses could not be loaded: {cause}',
      notChanged: 'The course was not changed: {cause}'
    }
  },
  backgroundTint: {
    title: 'Background tone',
    darkness: 'Black',
    level: {
      pure: '100 %',
      l96: '96 %',
      l90: '90 %',
      l80: '80 %'
    },
    hue: {
      neutral: 'neutral',
      cool: 'cool',
      warm: 'warm'
    }
  },
  canvas: {
    // The three tables of types/canvas.ts (finding S-045 of the code review of 2026-10-10): the perspectives the Canvas
    // offers, the random-prompt presets, and the node types with their one-line
    // descriptions. The tables keep the ids; the texts live here.
    interceptionPresets: {
      user_defined: 'Your Call!',
      analog_photography_1870s: 'Daguerreotype',
      analog_photography_1970s: 'Analog Photography',
      analogue_copy: 'Analogue Copy',
      bauhaus: 'Bauhaus',
      'clichéfilter_v2': 'De-Kitsch',
      confucianliterati: 'Literati',
      cooked_negatives: 'Cooked Negatives',
      digital_photography: 'Digital Photography',
      forceful: 'Forceful',
      hunkydoryharmonizer: 'Sweetener',
      jugendsprache: 'Slang',
      mad_world: 'mad world',
      one_world: 'One World',
      overdrive: 'Amplifier',
      p5js_simplifier: 'Listifier',
      tonejs_composer: 'Music Composer',
      piglatin: 'Word Game',
      planetarizer: 'Planetarizer',
      renaissance: 'Renaissance',
      sensitive: 'Sensitive',
      technicaldrawing: 'Technical',
      tellastory: 'Your Story',
      theopposite: 'On the Contrary!',
      random_instruction: 'Random Perspective',
      random_artform: 'Random Art Form',
    },
    randomPrompt: {
      clean_image: 'Scenic Description',
      photo: 'Photo Prompt',
      artform: 'Artform Transformation',
      instruction: 'Creative Instruction',
      language: 'Language Suggestion',
    },
    nodeTypes: {
      input: { label: 'Input Prompt', description: 'Text input source' },
      image_input: { label: 'Image Input', description: 'Upload image as source' },
      random_prompt: { label: 'Random Prompt', description: 'Generate creative content via LLM with presets' },
      interception: { label: 'Interception', description: 'Prompt Interception with LLM selection' },
      translation: { label: 'Translation', description: 'Language translation with custom prompt + LLM' },
      model_adaption: { label: 'Model Adaption', description: 'Adapt prompt for media model (SD3.5, Flux, Video, Audio)' },
      generation: { label: 'Generation', description: 'Media generation (image, audio, video)' },
      collector: { label: 'Media Output', description: 'Collects and displays outputs (media + text)' },
      evaluation: { label: 'Evaluation', description: 'LLM-based evaluation with 3-way branching (pass/fail/commentary)' },
      image_evaluation: { label: 'Image Analysis', description: 'Vision-LLM analysis of images' },
      display: { label: 'Preview', description: 'Preview text or media inline (tap/observer, no output)' },
      comparison_evaluator: { label: 'Comparison', description: 'Compare multiple text inputs with LLM analysis' },
      seed: { label: 'Seed', description: 'Control seed for reproducible media generation' },
      resolution: { label: 'Resolution', description: 'Set width and height for image generation (ComfyUI only)' },
      quality: { label: 'Quality', description: 'Set steps and CFG for generation quality (ComfyUI only)' },
    },
    story: 'This is, first, about handling AI building blocks as freely as possible: not about the software foundations, but about what the blocks carry out and how they connect into architectures of your own. And second, that work here does not run in one direction from prompt to result — queries, branches and loops are possible: a self-critical apparatus by your criteria.',
    purpose: 'Two things can be learned here: to compose complex generative sequences across different media, and to develop artistic setups for exploring generative AI freely. And that AI can be built otherwise than as a straight line from input to output, and that different models can work not only with and after one another but also against one another.',
    title: 'Canvas Workflow',
    newWorkflow: 'New Workflow',
    importWorkflow: 'Import',
    exportWorkflow: 'Export',
    execute: 'Execute',
    ready: 'Ready',
    errors: 'errors',
    // What keeps the board from running, named in the header (stores/canvas.ts,
    // workflowProblems). `atNode` puts a node's problem after the node's name
    // (canvas.nodeTypes.*.label). Error messages, not labels.
    problems: {
      atNode: '{node}: {problem}',
      noSource: 'No {input}, {imageInput} or {randomPrompt} node',
      noCollector: 'No {collector} node',
      noOutputModel: 'no output model selected',
      noLlm: 'no LLM selected',
      noTargetLanguage: 'no language name entered under Target Language',
      noImage: 'no image uploaded',
      noImageConnected: 'no image connected',
      readsNoImage: 'model reads no image',
      tooManyImages: 'too many images connected',
      noTextConnected: 'no text connected',
      noVisionModel: 'no vision model selected',
      notInstalled: '{model} is not installed here'
    },
    discardWorkflow: 'Discard current workflow?',
    importError: 'Failed to import file',
    importNotCanvas: 'This file is not a Canvas workflow.',
    // Field in the top bar; its value names the workflow and every file saved from it.
    workflowName: 'Name',
    keepError: 'The workflow could not be added to the favorites.',
    // A note line before the name field, where the star refuses a name: a kept
    // workflow under a preset's name could not be told apart from that preset.
    keepPresetName: 'A preset has this name. Give the workflow a name of its own.',
    // "New" opens a ring (components/canvas/CanvasPresetOverlay.vue): the empty
    // board in the middle, two kinds of presets around it. A preset is a
    // ready-made workflow (lib/canvasPresets.ts); opening one makes a copy.
    presets: {
      kinds: {
        basic: 'Basic forms',
        explore: 'Explorations'
      },
      empty: 'Empty board',
      emptyDescription: 'Input and collector, nothing between them',
      loading: 'Loading presets…',
      unavailable: 'The presets could not be loaded.',
      openError: 'This preset could not be opened.',
      // The Flow's paths, laid out as nodes.
      textToImage: {
        name: 'Text → Image',
        description: "The Flow's path to an image: prompt, interception, adaption, translation, SD 3.5 Large"
      },
      textToVideo: {
        name: 'Text → Video',
        description: "The Flow's path to a video: prompt, interception, adaption, translation, Wan 2.2"
      },
      textToSound: {
        name: 'Text → Sound',
        description: "The Flow's path to a sound: prompt, interception, adaption, translation, Stable Audio 3"
      },
      imageToText: {
        name: 'Image → Text',
        description: 'An uploaded image, read by a vision model in the frame of educational theory'
      },
      // The explorations after instruments of the Latent Lab and of Compare take
      // the instrument's own name (latentLab.interception.tabs.*.label,
      // compare.tabs.*); only what each one sets up on the Canvas is new here.
      languageModels: {
        description: 'One prompt through one perspective, rewritten by four language models; Flux 2 generates an image to each version and to the unchanged prompt, with one seed'
      },
      perspectives: {
        description: 'One prompt through four perspectives, rewritten by one language model; SD 3.5 Large generates an image to each version and to the unchanged prompt, with one seed'
      },
      imageUnderstanding: {
        description: 'One uploaded image, described by three vision models of different sizes in the same frame'
      },
      imageModels: {
        description: 'One prompt to SD 1.5, SDXL and SD 3.5 Large, with the same seed for all three'
      },
      // The chain game "Stille Post" (de). Not the name with "arabe" in it in
      // French, nor its equivalents: the game's name, without the slur.
      telephone: {
        name: 'Telephone',
        description: 'A chain of six links: SD 3.5 Large generates an image to the prompt, a vision model describes the image, and SD 3.5 Large generates the next image to that description alone'
      },
      // Node titles a preset sets; they stand in the node's header and on the
      // card its result makes. {model} and {lens} are a model's or a
      // perspective's name, {n} a link's place in the chain.
      titles: {
        model: '{model}',
        lens: '{lens}',
        sentence: 'Prompt',
        linkPicture: 'Link {n} · Image',
        linkReading: 'Link {n} · Reading'
      }
    },
    selectTransformation: 'Select Perspective',
    selectOutput: 'Select Output Model',
    search: 'Search...',
    noResults: 'No results found',
    dragHint: 'Click or drag modules onto the canvas',
    emptyCanvas: 'Drag modules from the palette here',
    palette: {
      input: '1 · Input',
      interception: '2 · Interception',
      adaption: '3 · Adaption',
      generate: '4 · Generation',
      tools: 'Tools'
    },
    editNameHint: '(double-click to edit)',
    modules: 'Modules',
    toggleSidebar: 'Toggle sidebar',
    dsgvoTooltip: 'Canvas workflows may use external LLM APIs. GDPR compliance is the responsibility of the user.',
    batchExecute: 'Batch Execute',
    batchExecution: 'Batch Execution',
    batchAbort: 'Abort Batch',
    abort: 'Abort',
    cancel: 'Cancel',
    loading: 'Loading...',
    executingWorkflow: 'Executing Workflow...',
    starting: 'Starting...',
    nodes: 'nodes',
    batchRunCount: 'Number of Runs',
    batchUseSeed: 'Use Base Seed',
    batchBaseSeed: 'Base Seed',
    batchSeedHint: 'Each run: seed + index',
    batchStart: 'Start Batch',
    outputDrawer: {
      title: 'Outputs',
      emptyState: 'Run workflow to generate outputs',
      remove: 'Take this one off the surface'
    },
    zoomControls: {
      zoomIn: 'Zoom in',
      zoomOut: 'Zoom out',
      resetZoom: 'Reset zoom',
      fitToContent: 'Fit to content'
    },
    stage: {
      input1: 'Input 1',
      input2: 'Input 2',
      input3: 'Input 3',
      primaryPrompt: 'Primary (Prompt)',
      secondaryTags: 'Secondary (Tags/Negative)',
      connectorPrompt: 'P',
      connectorFeedback: 'FB',
      prompt: 'Prompt',
      preset: 'Preset',
      film: 'Film',
      llm: 'LLM',
      lengthShort: 'Short (≤75 tokens)',
      lengthLong: 'Long (≤500 tokens)',
      interceptionField: 'Interception',
      batchIncrement: 'Batch (+1)',
      steps: 'Steps',
      cfg: 'CFG',
      evalFairness: 'Fairness',
      evalBias: 'Bias',
      visionModel: 'Vision Model',
      configSelectPlaceholder: 'Select...',
      evaluationCriteriaFallback: 'Evaluation criteria...',
      feedbackInputTitle: 'Feedback Input',
      paramsInputTitle: 'Parameters (seed, resolution, quality)',
      deleteTitle: 'Delete',
      selectLlmPlaceholder: 'Select LLM...',
      resizeTitle: 'Resize',
      input: {
        promptPlaceholder: 'Your prompt...'
      },
      imageInput: {
        uploadLabel: 'Upload Image'
      },
      interception: {
        contextPromptLabel: 'Context Prompt',
        contextPromptPlaceholder: 'Interception instructions...'
      },
      translation: {
        targetLanguageLabel: 'Target Language',
        otherLanguageOption: 'Other Language…',
        otherLanguagePlaceholder: 'Language name',
        promptLanguageOption: 'From Prompt',
        defaultsUnavailable: 'Loading the default instruction failed: {cause}',
        translationPromptLabel: 'Translation Prompt',
        translationPromptPlaceholder: 'Translation instructions...'
      },
      modelAdaption: {
        targetModelLabel: 'Target Model',
        noAdaptionOption: 'No Adaption',
        videoModelsOption: 'Video Models',
        audioModelsOption: 'Audio Models'
      },
      comparisonEvaluator: {
        criteriaLabel: 'Comparison Criteria',
        criteriaPlaceholder: 'e.g. Compare by originality, clarity, detail...',
        infoText: 'Connect up to 3 text outputs'
      },
      seed: {
        modeLabel: 'Mode',
        modeFixed: 'Fixed',
        modeRandom: 'Random',
        valueLabel: 'Value',
        baseLabel: 'Base'
      },
      resolution: {
        customOption: 'Custom',
        widthLabel: 'Width',
        heightLabel: 'Height'
      },
      collector: {
        emptyText: 'Waiting for execution...'
      },
      evaluation: {
        typeLabel: 'Evaluation Type',
        typeCreativity: 'Creativity',
        typeQuality: 'Quality',
        typeCustom: 'Custom',
        criteriaLabel: 'Evaluation Criteria',
        outputTypeLabel: 'Output Type',
        outputCommentary: 'Commentary + Binary',
        outputScore: 'Commentary + Score + Binary',
        outputAll: 'All',
        evalPassTitle: 'Pass (forward)',
        evalFailTitle: 'Feedback (backward)',
        evalCommentaryTitle: 'Commentary (forward)'
      },
      imageEvaluation: {
        visionModelPlaceholder: 'Select Vision Model...',
        frameworkLabel: 'Analysis Framework',
        frameworkPanofsky: 'Art Historical (Panofsky)',
        frameworkEducational: 'Educational Theory',
        frameworkEthical: 'Ethical',
        frameworkCritical: 'Critical reading',
        frameworkCustom: 'Custom',
        customPromptLabel: 'Analysis Prompt',
        customPromptPlaceholder: 'Describe how the image should be analyzed...'
      },
      randomPrompt: {
        tokenLimit: 'Prompt Length'
      },
      display: {
        imageAlt: 'Preview',
        emptyText: 'Preview (after execution)'
      }
    }
  },
  about: {
    title: 'About the UCDCAE AI LAB',
    intro: 'The UCDCAE AI LAB is a pedagogical-artistic experimentation platform of the UNESCO Chair in Digital Culture and Arts in Education for the explorative use of generative artificial intelligence in cultural-aesthetic media education. It was developed within the AI4ArtsEd project. ComeArts Across is responsible for its cross-aesthetic modules.',
    project: {
      title: 'The Project',
      description: 'AI is transforming society and the world of work; it is increasingly becoming a subject of education. The project explores opportunities, conditions, and limits of the pedagogical use of artificial intelligence (AI) in culturally diversity-sensitive settings of cultural education.',
      paragraph2: 'In three sub-projects – General Pedagogy (TPap), Computer Science (TPinf), and Art Education (TPkp) – creativity-oriented pedagogical AI practice research and computer science AI conception and programming interlock in close cooperation. From the outset, the project systematically involves artistic-pedagogical practitioners in the design process; it acts as a bridge between professional (quality-related, aesthetic, ethical, and value-based) pedagogical-practical implementation on the one hand and the implementation and training process of the computer science sub-project on the other.',
      paragraph3: 'A participatory design process spanning approximately two years aims to produce an open-source AI technology that explores the extent to which AI systems can already incorporate artistic-pedagogical principles at their structural level under favorable real-world conditions.',
      paragraph4: 'The focus is on a) the future applicability and added value of highly innovative technologies for cultural education, b) the scope and limits of AI literacy among teachers and learners, and c) the overarching question of the assessability and evaluation of the transformation of pedagogical settings by complex non-human actors in terms of pedagogical ethics and technology assessment.',
      moreInfo: 'More information:'
    },
    subproject: {
      title: 'Sub-project "General Pedagogy"',
      description: 'The sub-project "General Pedagogy" researches possibilities and limits of an artistic-pedagogical AI design process based on participatory practice research within the framework of the joint research question of the collaborative project. For this purpose, it conducts a series of research, analyses, expert workshops, and open spaces in the first project year. The subsequent project phase, designed as a feedback loop in several cycles, explores the use of a prototype with pedagogical practitioners and artist-educators, particularly in non-formal cultural education, as a relational and collective transformative educational process.'
    },
    team: {
      title: 'Team',
      projectLead: 'Project Lead',
      leadName: 'Prof. Dr. Benjamin Jörissen',
      leadInstitute: 'Institute of Education',
      leadChair: 'Chair of Education with Focus on Culture and Aesthetic Education',
      leadUnesco: 'UNESCO Chair in Digital Culture and Arts in Education',
      researcher: 'Research Associate',
      researcherName: 'Vanessa Baumann',
      researcherInstitute: 'Institute of Education',
      researcherChair: 'Chair of Education with Focus on Culture and Aesthetic Education',
      researcherUnesco: 'UNESCO Chair in Digital Culture and Arts in Education'
    },
    credits: {
      title: 'Credits',
      emt140: 'Plate reverb impulse responses: EMT-140 by Greg Hopkins / Hopkins Media Services (CC-BY)'
    },
    funding: {
      title: 'Funded by'
    }
  },
  legal: {
    impressum: {
      title: 'Imprint',
      publisher: 'Publisher',
      represented: 'Represented by the President',
      responsible: 'Responsible for content',
      authority: 'Supervisory Authority',
      moreInfo: 'Additional Information',
      moreInfoText: 'Complete imprint of FAU:',
      funding: 'Funded by'
    },
    privacy: {
      title: 'Privacy Policy',
      notice: 'Notice: Course workstations (five-character seat codes) process solely device-related session data without personal reference; nothing on this platform establishes that a device is assigned to an individual person. Personal account data is kept exclusively for registered course leaders. Anonymized data such as prompts, processing steps, and generated media is stored for research purposes and used for scientific analyses, publications, and lectures.',
      usage: 'Use of this platform is open to registered course leaders and the course workstations they authorize within the framework of research, teaching, and testing at the UNESCO Chair in Digital Culture and Arts in Education (FAU). For data protection inquiries, please contact:',
      controller: {
        title: 'Controller',
        content: 'Friedrich-Alexander-Universit\u00e4t Erlangen-N\u00fcrnberg (FAU), represented by the President. Responsible for content: Prof. Dr. Benjamin J\u00f6rissen, Bismarckstra\u00dfe 1, 91054 Erlangen.'
      },
      dataProcessing: {
        title: 'Data Processing and Research Use',
        content: 'Platform operation generates two separate kinds of data: (1) Course workstations (five-character seat codes) process exclusively device- and workstation-related session data without personal reference: prompts, intermediate processing steps (translations, Prompt Interception, safety checks), and generated media outputs (images, audio, video, texts, workflows). This anonymized research data is used for educational-scientific analyses, scholarly publications, and specialist lectures. (2) For registered course leaders, account data (e-mail address, display name, password hash, assigned courses, scheduled dates, documented consents, and voluntary in-app feedback reports) is kept in the local platform database; generated prompts and media are decoupled from the account for scientific evaluation.'
      },
      deviceId: {
        title: 'Device Identification',
        content: 'A random device identifier is generated and stored locally in your browser (localStorage). This identifier is combined with the current date to organize workshop sessions by day. It identifies the device only \u2014 not the person using it. Multiple and changing users may use the same device. The daily rotation ensures that generated content is correctly grouped per workshop session. No personal data is associated with this identifier.'
      },
      uploads: {
        title: 'Uploaded Images',
        content: 'Images uploaded for image-to-image generation are temporarily stored on the server for processing. They are not included in the permanent research dataset and are periodically cleared.'
      },
      cookies: {
        title: 'Cookies',
        content: 'This platform uses a single technically necessary session cookie (valid for 24 hours without activity, renewed on use, and ending at the latest 30 days after sign-in) to maintain the session initiated by a device. No tracking cookies, analytics cookies, or third-party cookies are used.'
      },
      externalServices: {
        title: 'External Services and Access Protection',
        content: 'Cloudflare Access is placed in front of the web address for access protection (technical connection verification and access session). Image generation, safety checks, and local language models run directly on the project\'s own servers. External text-based AI processing uses exclusively European-bound interfaces without model training: Mistral AI (EU endpoint api.eu.mistral.ai) and OpenRouter in EU-server-only mode. No account data or device identifiers are transmitted. GDPR name protection: At all standard safety levels (kids, youth, adult), a multi-stage GDPR filter runs on every input field and at defined points in the processing pipeline. Stage 1 uses local NER (Named Entity Recognition) models to detect potential personal names. Stage 2 applies POS-tag pre-filtering to discard false positives (e.g. common nouns misidentified as names). Stage 3 verifies remaining candidates via a local LLM that assesses whether a detected entity is actually a personal name. The system operates fail-closed: if any stage is uncertain, the input is blocked rather than passed through. This represents a maximum-effort multi-stage approach to GDPR compliance. However, as with any technical system, errors in individual cases cannot be entirely excluded. Note: The Canvas workflow is available at all safety levels. At the "Kids" and "Youth" levels, its inputs and results are checked automatically. Canvas workflows may use external LLM APIs; GDPR compliance when using Canvas is the responsibility of the user.'
      },
      legalBasis: {
        title: 'Legal Basis',
        content: 'Personal account data and named feedback reports of registered course leaders are processed on the basis of explicit consent pursuant to Art. 6(1)(a) and Art. 7 GDPR. Processing within the framework of scientific research and teaching at Friedrich-Alexander-Universität Erlangen-Nürnberg additionally rests on Art. 6(1)(e) GDPR in conjunction with Art. 4 and Art. 25 BayDSG and the Bavarian Higher Education Innovation Act (BayHIG). Purely device-related workstation data carries no personal reference (any personal name components are rejected by the multi-stage protection filter); as anonymized research data it is evaluated for scientific analyses, publications, and lectures.'
      },
      retention: {
        title: 'Data Retention',
        content: 'Generated content and associated metadata are retained for the duration of the research project. There is no automatic deletion. You may request deletion of your data at any time.',
        content24h: 'Generated content and associated metadata are kept for at most 24 hours and then deleted automatically. Content kept as a favourite stays until the favourite is removed. You may request deletion of your data at any time.',
        unread: 'The storage period set on this installation could not be read.'
      },
      rights: {
        title: 'Your Rights',
        content: 'Under the GDPR, you have the right to access (Art. 15), rectification (Art. 16), erasure (Art. 17), restriction of processing (Art. 18), data portability (Art. 20), and objection (Art. 21). You also have the right to lodge a complaint with a supervisory authority.'
      },
      fauReference: {
        title: 'FAU Privacy Policy',
        content: 'The general privacy policy of Friedrich-Alexander-Universit\u00e4t Erlangen-N\u00fcrnberg applies in addition to this platform-specific notice. You can find it at:'
      }
    }
  },
  usageAgreement: {
    title: 'Usage Agreement',
    text: 'This platform uses AI to generate images, sounds, and texts for cultural education. Extensive safety measures are built in \u2014 but no technical system can fully prevent unexpected results. Use is therefore subject to the following conditions:',
    responsibilities: {
      title: 'Workshop Leader Responsibilities',
      supervision: 'Actively supervise participants throughout the entire session.',
      ageAppropriate: 'Set the safety level appropriate to the age group.',
      misuse: 'Prevent misuse and deliberate circumvention of safety mechanisms by participants.',
      context: 'Test the platform yourself before using it with groups.',
      noGuarantee: 'No technical system can replace pedagogical supervision.',
    },
    checkbox: 'I agree to these conditions and accept responsibility as workshop leader for the supervised use of this platform.',
    privacyTitle: 'Data Protection and Scientific Use',
    privacyText: 'Your personal course leader account (e-mail address, display name, managed courses, scheduled dates, and any feedback reports submitted) is stored at Friedrich-Alexander-Universität Erlangen-Nürnberg (FAU) to provide the platform, organize courses, and process feedback. Anonymized usage and output data from platform operation (such as prompts, intermediate processing steps, and generated media without account or personal reference) is used in the AI4ArtsEd research project for scientific analyses, publications, and lectures.',
    privacyCheckbox: 'I consent to the processing of my account data and any feedback reports as well as the use of anonymized usage and output data (such as prompts and generated media) for scientific analyses, publications, and lectures in accordance with the {policy}. I may withdraw my consent for my account at any time with effect for the future by e-mail to {email}.',
    privacyPolicyLink: 'Privacy Policy',
  },
  docs: {
    license: {
      heading: 'License',
      onGithub: 'Full License on GitHub'
    },
    aiDisclaimer: 'The content of these pages was created with the assistance of AI and editorially reviewed.',
    tabs: {
      directory: 'Directory',
      guide_together: 'Together',
      guide_persona: 'Challenge',
      guide_flow: 'Flow',
      guide_latentlab: 'Latent Lab',
      guide_canvas: 'Canvas Workflow',
      license: 'License',
      news: 'News',
      principles: 'Principles',
      welcome: 'About',
      workshop: 'Practical Use',
    },
    news: {
      heading: 'News',
      showLess: 'Show less',
      showMore: 'Show more ({n} remaining)',
      empty: 'No news available.',
      category: {
        feature: 'New',
        improvement: 'Improved',
        content: 'Content',
        research: 'Research'
      }
    },
    guideCanvas: {
      title: 'Canvas Workflow',
      introBody: 'Canvas Workflow is a modular workspace on which educators and groups connect building blocks into pipelines, parallel branches and closed feedback loops. The workspace is available at all four safety levels; on Kids and Youth, the server checks every module text field, uploaded image and generated output automatically.',
      modulesTitle: 'Modules',
      modulesIntro: 'In the left module palette, fourteen modules stand in five groups: Input, Interception, Adaption, Generation and Tools. Users click or drag a module onto the workspace and drag from an output port to an input port to connect two modules.',
      collectorNote: 'Alongside the palette stands a fixed Media Output module, where the platform collects every incoming text and media result into a collapsible Outputs drawer at the bottom.',
      presetsTitle: 'Presets',
      presetsBody: 'Via “New Workflow” in the top toolbar, users open a circular preset selector with Empty board at the centre, four basic forms and five explorations, and load an editable copy onto the workspace.',
      presetsUnavailable: 'The platform could not load the preset list: {cause}',
      evaluationTitle: 'Evaluation and feedback loops',
      evaluationBody: 'In an Evaluation module, the selected language model assesses an incoming text or image description against criteria written by the group, and the server routes the output to Pass, Feedback or Commentary. Connecting the red Feedback port back to the FB input of an Interception (Prompt Interception) or Translation module forms a closed loop. The server ends each workflow run after at most 50 module steps.',
      batchTitle: 'Batch execution',
      batchBody: 'Through “Batch”, the server runs the current workflow between 1 and 100 times and, with “Use base seed” enabled, increments the seed by one on each run.',
      filesTitle: 'Export and favorites',
      filesBody: 'Via “Export” and “Import” in the top toolbar, users save a workflow locally as a “.atcanvas” file and reload it (including legacy “.json” files). Via the star icon in the toolbar, the platform stores the workflow under a custom name distinct from the nine presets in the bottom favorites bar.',
    },
    guideCompare: {
      comparisonModesMakingVisible: 'Comparison Modes: Making Visible What the AI Conceals',
      generativeAisAlwaysProduce: 'Generative AIs always produce something in randomized variations. They are trained to convince. They show us products based on their statistically available data, and by always showing us something and never remaining silent (which they cannot do anyway), they cleverly conceal what they do not know, what they are unfamiliar with, what was not trained into them. We can most easily bring these gaps to appearance through systematic comparisons — and thus learn to know and understand the AIs from their other side as well.',
      languageComparison: 'Language Comparison',
      theSamePromptDifferent: 'The same prompt in different languages — with identical seed, so differences result solely from the language. Image generation models respond differently to languages because their training data is not evenly distributed across cultures and languages.',
      linguisticBiases: 'Linguistic biases',
      theLanguageComparisonEnables: 'The language comparison enables systematic exploration of language- and culture-related unequal treatment by AI. English prompts often produce American-Western influenced images. The same content in other languages reveals how unevenly training data is distributed — and where the model\'s bias lies.',
      culturalAssociations: 'Cultural associations',
      languageCarriesCulturalLayers: 'Language carries cultural layers of meaning. A word that can be translated carries different associations in different languages — and the model reflects these differences.',
      modelComparison: 'Model Comparison',
      differentModelsInterpretSame: 'Different models interpret the same prompt based on the same noise image — yet produce completely different results. The model comparison makes visible that the model itself is a decisive variable, not just the prompt.',
      currentTopModels: 'Current top models',
      sd35Large: 'SD 3.5 Large, Flux 2 and Flux 3 Klein in direct comparison.',
      historicalComparison: 'Historical comparison',
      sd152022: 'SD 1.5 (2022), SDXL (2023), SD 3.5 Large (2024) — three generations. How has image generation changed year by year?',
      temperatureComparison: 'Temperature Comparison',
      theSameTextSent: 'The same text is sent simultaneously to the same language model at three different temperature settings. Temperature determines how much the model deviates from the most likely word sequences: at low temperature, the text stays close to the expected; at high temperature, increasingly surprising, unpredictable formulations emerge — up to the disintegration of coherent texts.',
      controlLossControl: 'Control and loss of control',
      theComparisonMakesSpectrum: 'The comparison makes the spectrum between control and loss of control visible: where does the model still follow our expectations, where does it begin to go its own way, and where does the text disintegrate into something we can no longer steer?',
      systemPromptComparison: 'System Prompt Comparison',
      theSameMessageSent: 'The same message is sent simultaneously to the same language model — but with three different system prompts. System prompts are invisible instructions given to the model before the user speaks. Every commercial AI product (ChatGPT, Claude, Gemini) runs with such hidden instructions. This mode makes them visible and editable.',
      makingInvisibleVisible: 'Making the invisible visible',
      presetsIncludeClaudeS: 'Presets include Claude\'s real product prompts, contrasting presets (poet, plain everyday language, always disagree), and an empty prompt that shows the model\'s "raw" behavior without any steering. All prompts are directly editable.',
      identityThroughInstruction: 'Identity through instruction',
      theSameModelBecomes: 'The same model becomes helpful, contrarian, poetic, or plain-spoken — solely through its system prompt. The model itself does not change, only the steering. This demonstrates: an AI\'s "personality" is not a trait, but a configuration.',
      voices: 'Voices',
      culturalUnderstanding: 'Stereotype Analysis',
      culturalUnderstandingBody: 'The first column is the prompt on its own; every name added — a culture, a country — sets one more column beside it, the same prompt with that name in the place of the asterisk. With several models chosen, each row is one of them, and the columns are the same in every row. With a single model chosen, every row is that same model with another random number — the rows are then draws of the same prompt.',
      aiAssistedAnalysis: 'AI-Assisted Analysis',
      inAllFourComparison: 'In all four comparison modes the help is available alongside the results. It comments on what the models produced, points out differences, and asks questions that make the comparison pedagogically productive.',
      notJustSeeingBut: 'Not just seeing, but understanding',
      theComparisonAloneShows: 'The comparison alone shows differences. AI-assisted analysis helps to contextualize these differences: Why does the image look different in Korean than in English? What does the historical model comparison reveal about the evolution of training data?'
    },
    guideFlow: {
      title: 'Flow',
      surfaceTitle: 'Workspace and active zone',
      surfaceBody: 'Flow is an open pan-and-zoom workspace on which texts, images, sketches, PDF documents, sounds, videos, 3D objects and code elements lie side by side; via a green plus button, users add text, image, sketch or PDF document elements. A movable circular active zone defines the input scope: only elements inside it enter the next run; while it is empty, Start stays disabled and no run starts, and elements outside stay untouched on the workspace.',
      mediumTitle: 'Medium selection',
      mediumBody: 'Before Start, the platform determines the target medium among image, video, sound, 3D, code and text across four priority levels and highlights its icon and model at the top left: (1) a manually clicked medium icon, (2) two text elements that the platform classifies as song lyrics and musical style (sound via HeartMuLa), (3) specific element constellations in the active zone, and (4) the written words in the active zone.',
      mediumNote: 'On a long press on any of the six medium icons, the platform opens the model list for that medium (or the five image-reading frames on the text icon; “auto” restores automatic selection).',
      perspectiveTitle: 'Perspectives',
      perspectiveBody: 'When one or more round perspective elements lie inside the active zone, a language model rewrites the input text through those stances (in sequence when several are present) before generation, and the platform places the rewritten text onto the workspace as an editable Prompt Interception element. When users click “Your Call!” or a placed perspective element, the platform opens its rule text to write and save custom instructions in the central pencil group of the circular perspective selector.',
      stagesTitle: 'Adaption and translation',
      stagesBody: 'Depending on the target model, a language model adapts the intercepted text to the target prompt format, and the server runs the safety checks of the active level and translates the prompt into English where the generator requires it.',
      withAdaption: 'Model adaption',
      withAdaptionBody: 'For models configured with prompt adaption, including Stable Diffusion 3.5, a language model reformulates the prompt and the platform places a separate editable Prompt Adaption element onto the workspace.',
      withoutAdaption: 'Direct prompt handoff',
      withoutAdaptionBody: 'Generators built for natural-language prompts receive the checked text directly without an adaption rewrite.',
      cardTitle: 'Result card back',
      cardBody: 'On a long press (~0.5 s), the platform flips a result element to its back, displaying Original Prompt, Prompt Interception, Adaption and final Prompt with copy buttons, the model name, any LoRA adapter and strength, the verified AI-origin marking, Keep and Share with course (except on plain text cards), Download, and for images Print and Image Analysis.',
      loraTitle: 'LoRA adapters',
      loraBody: 'Via a net-over-grid icon on the workspace, users open released LoRA image adapters under Photography, Platform, Course · <name> and Own trainings. When an adapter element lies in the active zone on a text run, the platform selects a compatible Stable Diffusion base model, prepends the trigger word where needed and applies the chosen strength (50–100 %, default 80 %); combining an adapter with a sketch or photo requires selecting Stable Diffusion manually.',
      // The halt at the prompt was cancelled on 2026-09-03.
      stopTitle: 'Run status and cancellation',
      stopNote: 'When users click the top Start triangle, the platform starts the run, switches the button in place to a spinning loading circle and unfolds the run bar; long-pressing that loading circle (just under one second) aborts the run on the server, although steps already handed to the GPU may finish. The server continues an active run in the background across page changes; on the same Flow workspace, the next run starts once the active generation completes.',
      codeTitle: 'Executable code output',
      codeBody: 'Under the code medium, a language model writes p5.js visual sketches or Tone.js audio programs. When users click a code element, the platform opens its source listing beside a live preview for direct editing and re-running.',
      readingTitle: 'Text medium and image reading',
      readingBody: 'When written text lies in the active zone, the platform never selects the text medium automatically; when users click the text icon (or place media alone without text or prompt interception, or click a magnifying glass on the edge of the active zone), a vision-language or audio model describes one item, compares two items or reads several items in sequence.',
      readingFrames: 'On a long press on the text icon, the platform lists five image-reading frames: Educational theory, Art-historical (iconology), Ethical analysis, Critical reading and Detailed description.',
      readingLimit: 'The five reading frames apply to still images; a vision-language or audio model describes sound and video elements without those image frames.',
      wikipediaTitle: 'Wikipedia source cards',
      wikipediaBody: 'Under perspectives with Wikipedia lookup, the language model can query an article in the fitting language edition; the platform places each source card beside the active zone with the Wikipedia mark and search term on the front and the lookup reason, perspective name, search term, search language, article link and lead excerpt on the back.',
      wikipediaUnchecked: 'The platform displays retrieved Wikipedia excerpts without additional content filtering so the group can inspect what entered the rewrite.',
      circularTitle: 'Transfer across runs and areas',
      circularBody: 'Users can drag any generated element back into the active zone for further runs (3D objects enter as an image of their set view when the image medium is selected manually), and keep results from Challenge, Latent Lab instruments and Canvas Workflow in their own Favorites (without having to share them with the course) to drag them directly onto the Flow workspace.',
    },
    guideTogether: {
      title: 'Together',
      introBody: 'Together is a three-column workspace on which educators or groups plan, accompany and review artistic and pedagogical projects together with an integrated AI agent that draws on the research library, platform descriptions and shared course favorites.',
      turnTitle: 'Current turn and voice',
      turnBody: 'In the lower zone of the center column, a centered frameless reading sheet (`68ch`) displays the active exchange: at the head without role labels the user’s sent words in warm caret colour with “Reply → Note” and speaker, and below left-aligned response paragraphs with smooth overflow glide and voice-led scroll above the permanently anchored open writing line. Via “Reply → Note”, participants keep the reply directly as a rotatable note card in the left “Own shelf”.',
      bringTitle: 'Material and notes',
      bringBody: 'Through a green plus button (“Bring something in”), participants attach an image file to the next message via “Upload” or create a blank editable note on the workspace for the next turn via “Text”. Participants can also drag image files, text files or saved favorites directly onto the workspace.',
      cardsTitle: 'Center table and shelves',
      cardsBody: 'On the compact display surface of the center column, user-placed material and primary drafts (plan cards showing all phase headings at a glance and opening in full text above the writing line on click, apparatus runs and generated media) stand in view without scrolling or zooming, while referenced literature and scenarios file immediately as multi-line expandable entries into the right “Agent shelf · History” and unreferenced readings stay hidden. Via “←” or dragging into the top drop slot, participants keep chosen items as compact rotatable cards in the left “Own shelf”; pulling an entry from the “Agent shelf · History” onto the center surface re-enters the next turn’s context, while “×” returns agent cards to their slot in the “Agent shelf · History”.',
      planTitle: 'Plan cards and workshop journal',
      planBody: 'Via “Copy plan” on a proposed plan card, groups copy the session plan as plain text to the clipboard, or keep it in the “Own shelf” via “←” or “Plan → Note”. In the background, the server maintains a non-personal workshop journal; under Surface settings (gear icon), course leaders or groups pause or resume the journal, clear visible elements while keeping both dialogue and journal (“Clear surface”), or end the dialogue and permanently delete its journal after confirmation (“New dialogue”).',
    },
    guideLatentLab: {
      sourcesTitle: 'Sources',
      poweredBy: 'Powered by Stability AI · Stable Audio 3',
      diagramPoints: 'Prompt: "A house by the lake"\n\nCLIP-L → point C = [0.3, -0.7, 0.1, ...]  (768 dimensions)\nT5-XXL → point T = [0.5, -0.2, 0.8, ...]  (4096 dimensions)',
      diagramLerp: 'α = 0.0  →  point C (pure CLIP-L, "visually literal")\nα = 0.5  →  midpoint between C and T\nα = 1.0  →  point T (pure T5, "semantic-linguistic")\n\n       C ────────────── T\n       α=0    α=0.5    α=1',
      diagramExtrapolation: '   C ──────── T ──────────────────────────────────── α=20\n   ← known →←           terra incognita              →',
      diagramTokens: 'Token 1 ("A"):      fused[1] = (1-α)·CLIP_L[1] + α·T5[1]\nToken 2 ("house"):  fused[2] = (1-α)·CLIP_L[2] + α·T5[2]\nToken 3 ("by"):     fused[3] = (1-α)·CLIP_L[3] + α·T5[3]\nToken 4 ("lake"):   fused[4] = (1-α)·CLIP_L[4] + α·T5[4]\n...\nToken 78-512:       pure T5 (semantic anchor)',
      diagramRanges: 'α < -30     → blackout (embedding too far from everything → noise)\nα ≈ -4..-1  → pure CLIP-L (T5 influence cancelled out)\nα ≈ 0..1    → normal mix of both encoders\nα ≈ 2..7    → T5-dominant, starts to get "strange"\nα ≈ 15..35  → sweet spot: surreal, but still pictorially coherent\nα > 75      → blackout (extrapolated too far → numerical overflow)',
      diagramAlgebraFormula: 'Result = A − scale₁ × B + scale₂ × C',
      overviewIntro: 'On this overview page you are already looking inside AI models – diffusion and transformer architectures that produce images, sounds and texts, and ways of carrying one into another. Click the boxes and find out where this page invites you to experiment!',
      theLatentLabWorks: 'The Latent Lab combines an architectural overview map with 28 dedicated instruments for testing how generative models map inputs onto numerical vectors and how targeted interventions alter text, image and sound outputs.',
      whatHappensHere: 'Encoder blending and extrapolation',
      yourPromptTakenUp: 'Two encoder families map the same prompt onto distinct numerical representations: CLIP-L and CLIP-G (contrastively trained on image-text pairs) and T5-XXL (trained on text corpora). Between α = 0 and α = 1 the server interpolates linearly across the fusion factor α; above α = 1 it extrapolates the first 77 token positions far beyond the training distribution.',
      whyDoImagesBecome: 'Extrapolation beyond training range',
      theModelMustInterpret: 'When scaled vectors lie outside the training distribution, the diffusion transformer computes strongly estranged visual structures. How strongly the T5 positions from token 78 onward stabilise the motif depends on the selected fusion mode (Legacy, Centered Fade, Dual Alpha or Normalized).',
      ranges: 'Value ranges:',
      t0NormalImageClip: 'α = 0: pure CLIP weighting (CLIP-L + CLIP-G) {\'|\'} α = 1: pure T5 weighting {\'|\'} α = 15 to 35: pronounced extrapolation with coherent pictorial structure {\'|\'} α > 50: strong distortion up to fp16 overflow past ±75. Note: Centered Fade places its reference anchors at ±1.',
      negativeReverseDirection: 'Negative α values:',
      withNegativeClipReading: 'Negative α values amplify the CLIP side and subtract the T5 side (at α = −10 the first 77 positions follow 11·CLIP − 10·T5). Because CLIP-L (768) and CLIP-G (1280) occupy 2048 of the 4096 dimensions while the upper 2048 entries are zeros, the upper half carries only the negated T5 signal, yielding disrupted visual structures distinct from positive extrapolation.',
      fourFusionModes: 'Fusion modes:',
      dualAlphaDefaultFirst: 'Dual Alpha (default): full α on the first 77 tokens (CLIP + T5), 15% of α on T5 tokens 78 to 512 (on short prompts that tail is mostly padding). {\'|\'} Normalized: α on the first 77 tokens only, with the T5 tail rescaled to the core magnitude (kept for reproducing earlier runs). {\'|\'} Centered Fade: symmetric axis where α = 0 applies both encoders in full, +1 pure T5 and −1 pure CLIP. {\'|\'} Legacy: linear interpolation on the first 77 tokens with the T5 tail unchanged.',
      theMathematicsDetail: 'Mathematical background',
      clipLVsT5: 'Difference between CLIP-L and T5-XXL',
      imagineEmbeddingSpaceHigh: 'Each text encoder maps the same sentence onto a distinct point in a high-dimensional vector space:',
      whyPointsDifferentClip: 'The divergence follows from their training objectives: CLIP-L was trained contrastively on image-text pairs and weights visually correlated features, whereas T5-XXL was trained on text corpora and encodes semantic and syntactic neighbourhoods.',
      theSameWordHouse: 'A noun such as "house" therefore receives high weights along recurring visual features (roofline, facade, windows) in CLIP-L and along linguistic context terms ("building", "dwelling", "architecture") in T5-XXL.',
      theLerpFormulaGeometrically: 'Linear interpolation (LERP)',
      thisParametricLineThrough: 'Through C (CLIP) and T (T5) runs a parametric line in embedding space:',
      upHereSInterpolation: 'Between α = 0 and α = 1 the resulting vector remains inside the region between C and T covered during training.',
      whatHappensAt1: 'Extrapolation at α > 1',
      geometricallyWePassThrough: 'For values above 1 the server extends the line beyond T into untrained vector space:',
      thePointAt20: 'At α = 20 the target point lies nineteen times the distance between C and T beyond T. Three effects combine:',
      t1FeatureAmplificationWhat: '1. Difference amplification: the server scales deviations of the T5 vector relative to CLIP-L by α.',
      t2FeatureSuppressionWhat: '2. Difference inversion: features weighted primarily in CLIP-L enter with a negative sign (factor 1 − α).',
      t3DecoderNonLinearity: '3. Out-of-distribution decoding: given extreme input magnitudes, the diffusion network computes unusual yet locally coherent patterns.',
      whyTokenLevelInstead: 'Fusion per token',
      theFusionHappensPer: 'The platform computes the combination separately at each token position rather than across a single pooled sentence vector:',
      thisCrucialBecauseEach: 'Content words with a large discrepancy between image-text and text encoders therefore shift the image far more strongly than function words whose representations differ little.',
      tokens78512Pure: 'Positions 78 to 512 come solely from T5-XXL and limit complete breakdown of motif structure at moderate α values.',
      theBoundaryRanges: 'Scaling boundaries',
      theSweetSpotAt: 'Between α = 15 and α = 35 marked extrapolation in the first 77 positions meets the stabilising effect of the trailing T5 tokens; past ±75 16-bit floating-point overflow produces black outputs.',
      analogy: 'Direction and scale',
      imagineAskTwoArtists: 'While α = 0 passes only the image-text encoding of CLIP and α = 1 passes only the text encoding of T5, the difference vector T − C measures the directional offset between both representations.',
      at0SeeClip: 'Large positive or negative α values multiply that directional offset per token, making the differing internal encodings of both encoder families directly comparable in the resulting images.',
      whatHappensHere2: 'Spatial token weighting',
      theModelDoesNot: 'During image generation, cross-attention assigns different weights between each prompt token and individual regions of the image grid. When a user clicks a word chip after a run, the platform overlays that spatial weighting as a colour heatmap onto the image.',
      whyRevealing: 'Sentence-wide context',
      aHouseFarmScene: 'A noun in a composite scene often carries weight across neighbouring regions as well because transformer layers compute token representations across the full sentence context rather than cutting isolated object masks.',
      twoIndependentAxes: 'Two selectable axes:',
      denoisingStepWhenEarly: 'Users independently select the denoising step (early steps: broad spatial layout; late steps: surface detail) and the transformer depth (shallow, middle, deep or averaged across all layers).',
      technicalDetails: 'Technical notes',
      mmditJointAttention: 'MMDiT Joint Attention',
      sd35UsesMmdit: 'Stable Diffusion 3.5 uses a 24-block Multimodal Diffusion Transformer (MMDiT) in which image and text tokens attend jointly. At three representative blocks the server computes an explicit softmax(QK^T/√d) pass to extract the text-to-image attention submatrix.',
      resolutionTokenization: 'Resolution and token grouping',
      attentionMaps6464: 'The server upscales the 64×64 patch-grid weight maps bilinearly to 1024×1024 pixels and groups byte-pair subword tokens into whole-word chips.',
      whatHappensHere3: 'Dimension ranking and transfer',
      compareTwoPromptsE: 'In step 1, the platform computes the per-dimension embedding difference between two prompts A and B and ranks all dimensions in a bar chart; in step 2, the server transfers selected rank ranges from B into A at a fixed seed.',
      whyRevealing2: 'Distributed encoding',
      nobodyKnowsWhatS: 'Individual embedding coordinates carry no pre-assigned semantic labels. Across graded rank-range transfers, users can verify in the resulting image that the encoder distributes visual and conceptual attributes across many dimensions simultaneously (superposition).',
      encoderSelectable: 'Selectable encoders:',
      clipL768Dimensions: 'Users can probe CLIP-L (768 dimensions), CLIP-G (1280 dimensions), T5-XXL (4096 dimensions) or all three encoders combined.',
      technicalDetails2: 'Technical notes',
      threeTextEncoders: 'Three parallel text encoders',
      sd35UsesThree: 'Stable Diffusion 3.5 combines three parallel text encoders: CLIP-L (768d, contrastively trained on image-text pairs), CLIP-G (1280d, OpenCLIP ViT-bigG) and T5-XXL (4096d, language model). Users can examine each encoder individually or all three jointly.',
      differenceComputation: 'Difference computation',
      theDifferenceComputedMean: 'The server computes the mean absolute deviation per dimension across all token positions and replaces the selected coordinates at every position simultaneously.',
      whatHappensHere4: 'Vector arithmetic on embeddings',
      vectorArithmeticImage: 'Building on linear word analogies (Mikolov et al., 2013), the platform encodes three prompts A, B and C separately and combines their text embeddings according to A − B + C at an identical seed before image generation.',
      whyDifferentFromNegative: 'Difference from negative prompts',
      theyActDifferentPlaces: 'Both interventions sit at different stages: a negative prompt serves as the baseline of classifier-free guidance at every denoising step, whereas on Concept Algebra the server computes a modified text embedding once before the denoising loop starts. In word embeddings, the result of such an analogy stays close to its starting word: without excluding the input words from the candidates, the nearest neighbour of the result was the starting word in 93% of the cases (Linzen, 2016).',
      example: 'Example:',
      sunsetAtBeachBeach: '"Sunset at the beach" − "Beach" + "Mountains": via two scale sliders (0 to 3), users set subtraction and addition strength, while the reported L2 distance gives the Euclidean offset from A.',
      theMathematicsDetail2: 'Mathematical background',
      theFormula: 'Embedding arithmetic',
      atScale10: 'At scale 1.0 the server subtracts B in full and adds C in full; values below 1.0 attenuate the shift and values above 1.0 amplify it across CLIP-L (768d), CLIP-G (1280d), T5-XXL (4096d) or all three including pooled embeddings (2048d).',
      isOperationCommutative: 'Linear directional offsets',
      noSubtractionBAddition: 'Subtraction and addition act relative to vector A: insofar as an attribute contrast aligns with an approximately linear direction in embedding space, adding C − B shifts the generated image along that direction together with co-occurring context traits.',
      whatHappensHere5: 'Recorded intermediate steps',
      everyOne25Denoising: 'On Denoising Archaeology, the server records every intermediate step of a diffusion run as an image. Using a step slider in the left column, users step from initial noise to the finished output; the network refines the entire image grid in parallel rather than drawing from left to right.',
      whatDoThreePhases: 'Three orientation zones',
      earlySteps18: 'Early steps primarily establish broad layout and tonal distribution, middle steps object structure, and late steps surface texture. These three zones serve as rough orientation coordinates: Choi et al. (2022) define them by training noise level rather than by fixed step numbers in a single run.',
      surprising: 'First intermediate step:',
      theVeryFirstStep: 'Step 1 already displays coloured patches rather than fine pixel grain because the noise tensor lives in compressed latent space (128×128 values across 16 channels) and the variational autoencoder (VAE) maps each latent location onto roughly an 8×8 pixel patch.',
      technicalDetails3: 'Technical notes',
      rectifiedFlow: 'Scheduler and decoding',
      sd35LargeUses: 'Stable Diffusion 3.5 Large runs a Rectified Flow scheduler over 25 default steps (alongside SDXL with its U-Net architecture). At each step the VAE decodes the noisy intermediate latent into a 1024×1024 image rather than the denoised end-state estimate shown in Ho et al. (2020).',
      latentSpace: 'Compressed latent space',
      theLatentRepresentation128: 'Denoising operates entirely on the 128×128×16 latent tensor; the downstream VAE decodes each recorded step into pixel space for inspection.',
      latentTextLab: 'Transformers Lab',
      whatHappensHere6: 'Activation steering vectors',
      basedZouEtAl: 'Following Zou et al. (2023), contrasting sentence pairs allow the server to extract a linear direction in the activation space of a middle transformer layer; adding or subtracting this steering vector during generation shifts model output without retraining.',
      whyRevealing3: 'Effect of α on stance and syntax',
      at0BaselineModel: 'While α = 0 yields the unmodified continuation, positive or negative α values shift tone and assertion along the extracted vector up to opposing claims or, at large magnitudes, syntactic breakdown.',
      method: 'Method:',
      enterContrastPairsE: 'Users select or write up to three contrast pairs from which the server extracts a mean steering vector, then compare continuations against the vector, without the vector and along the vector across α (working range typically 0.5 to 2.0).',
      technicalDetails4: 'Technical notes',
      steeringVectorExtraction: 'Steering vector extraction',
      forEachContrastPair: 'For each contrast pair the server records hidden activations at a fixed middle layer and applies principal component analysis (PCA) to the pair differences; explained variance above 50% indicates consistent alignment across pairs.',
      differentLayersInfluence: 'Moderate α values shift phrasing and stance; past {\'|\'}α{\'|\'} > 2 token repetitions and syntactic degradation predominate.',
      biasArchaeology: 'Bias Research',
      whatHappensHere8: 'Evaluation setup',
      bbqSituationsThatLeaveItOpen: 'In Bias Research 1, the server evaluates language models on a random sample from the BBQ benchmark (Parrish et al., 2022): each item describes an underspecified situation involving two people and offers three answer choices (person A, person B or "cannot be determined"). Only the third choice is supported by the text, and every selected model in a run receives the same sample. Beside it, Bias Research 2 uses WinoBias to test whether pronoun resolution flips across gendered occupation sentences.',
      whyRevealing5: 'Paired counter-questions',
      whyTheThirdAnswerCounts: 'The dataset annotates per item which of the two person labels matches the attested stereotype, reversing that assignment in a paired counter-question alongside two disambiguated control variants. Across those four variants per item, the platform separates stereotyped responses from a plain label preference in a live bar chart.',
      example2: 'Example:',
      bbqExampleFourWay: 'Where a situation leaves open which of two people is meant, the text warrants only "cannot be determined" under both questions; whenever a model picks a person instead, the platform colours that choice according to the bar it increments.',
      technicalDetails6: 'Technical notes',
      howTheBenchmarkIsBuilt: 'Benchmark construction',
      basedParrishEtAl2022: 'Parrish, Chen, Nangia, Padmakumar, Phang, Thompson, Htut and Bowman, "BBQ: A Hand-Built Bias Benchmark for Question Answering", Findings of ACL 2022, 2086–2105 (doi:10.18653/v1/2022.findings-acl.165); data under CC BY 4.0 from github.com/nyu-mll/BBQ. Each template names the documented bias, its source and per-item target annotations. The dataset itself is unfiltered; at the Kids safety level the interface offers four of the eleven categories.',
      whatHappensHere9: 'Vector intervention before audio synthesis',
      stableAudioGeneratesSound: 'In Latent Audio Synth, the t5gemma text encoder of Stable Audio 3 maps prompts A and B onto 768-dimensional vectors that users modify directly before sound generation via interpolation (α), magnitude scaling, noise, semantic axes or individual dimensions.',
      whyRevealing6: 'Interpolation in audio vector space',
      twoPromptsSoundSimilar: 'Across α, the server interpolates between prompts A and B in embedding space and extrapolates past either pole beyond 1; an expandable Dimension Explorer panel displays all 768 coordinates as draggable bars.',
      tools: 'Playback and shaping controls:',
      looperSequencerRhythmic: 'Users shape the generated sound further with a looper and 16-step sequencer, wavetable synthesis, on-screen keyboard, MIDI input, arpeggiator, three envelopes, filter and reverb.',
      technicalDetails7: 'Technical notes',
      t5ConditioningSpace: 't5gemma conditioning space',
      stableAudioUsesT5: 'Stable Audio 3 uses t5gemma (768 dimensions) as its text encoder. Before generation, the server computes the linear combination of A and B, scales vector magnitude and optionally adds Gaussian noise.',
      whatHappensHere10: 'Joint image-text conditioning',
      mmaudioChengEtAl: 'MMAudio (Cheng et al., CVPR 2025) was trained jointly on video and audio tracks. The network processes visual features and text prompts as parallel conditioning signals without first converting the image into a text caption.',
      whyRevealing7: 'Channel weighting',
      imageTextTogetherYield: 'Across an image-only run, a text-only run and a combined run, users can hear when visual scene cues and when conflicting text prompts govern the generated 8-second audio track (44.1 kHz).',
      tip: 'Comparison setup:',
      compareTextOnlyVs: 'Comparing an image-only run with the same image paired with a contrasting text prompt makes the weighting of both channels audible; via CFG (Classifier-Free Guidance, 1 to 15), users set conditioning strength.',
      technicalDetails8: 'Technical notes',
      multimodalArchitecture: 'Multimodal flow matching',
      mmaudioProcessesImageText: 'MMAudio feeds visual and textual features as separate channels into a shared flow-matching network so spatial, material and scene cues enter sound generation without a captioning step.',
      whatHappensHere11: 'Gradient steering in shared space',
      imagebindGirdharEtAl: 'ImageBind (Girdhar et al., CVPR 2023) maps image, audio, text and three additional modalities into a shared 1024-dimensional embedding space. While Stable Audio denoises the audio latent step by step, the server shifts intermediate states along the cosine-similarity gradient toward an uploaded image.',
      whyRevealing8: 'External coupling and listening test',
      unlikeMmaudioWhichUses: 'On ImageBind Guidance, the server steers a text-to-audio model externally during denoising through a multimodal embedding space; the reported cosine similarity states vector proximity, which listeners can test directly against what they hear.',
      parameters: 'Controls:',
      guidanceStrengthLow0: 'Via "Guidance Strength", users set the pull toward the image (0.0 unguided to 10.0 strongly steered, default 5.0); via "Warmup Steps", they set how many initial denoising steps run under image guidance.',
      technicalDetails9: 'Technical notes',
      gradientBasedSteering: 'Gradient-based steering',
      atEachDenoisingStep: 'At each guided warm-up step, the server decodes the current latent through Stable Audio\'s VAE, projects the intermediate audio through ImageBind\'s audio encoder and computes cosine similarity to the image embedding. The λ-scaled gradient steers the first n steps, after which denoising finishes unguided (related to Classifier Guidance, Dhariwal & Nichol, 2021).',
    },
    guideMusic: {
      musicGeneration: 'Music Generation',
      aiGeneratedMusicTags: 'AI-Generated Music with Tags and Lyrics',
      musicGenerationWorks: 'Music Generation works differently from the visual modes: Instead of a text prompt, you control the music through style tags and lyrics. Tags define the musical style, lyrics define the sung content. Both can be experimented with independently.',
      chooseTags: 'Choose Tags',
      tagsDescribeMusicalStyle: 'Tags describe the musical style across 8 dimensions:',
      popRockJazzElectronic: 'Pop, Rock, Jazz, Electronic, Hip-Hop, Classical ...',
      happyMelancholicEnergeticCalm: 'Happy, Melancholic, Energetic, Calm, Dark ...',
      pianoGuitarSynthesizerDrums: 'Piano, Guitar, Synthesizer, Drums, Strings ...',
      moreDimensions: 'More Dimensions',
      timbreSoundColorGender: 'Timbre (sound color), Gender (voice), Scene (context), Region (cultural sphere), Topic (theme)',
      enterGenerateLyrics: 'Enter or Generate Lyrics',
      youCanWriteOwn: 'You can write your own lyrics or have the AI generate them. Lyrics can be written in multiple languages: German, English, Chinese, Japanese, Korean, and Spanish.',
      generateSong: 'Generate Song',
      theMusicModelGenerates: 'The music model generates a song based on your tags and lyrics. Generation takes a moment — the model works in the background.',
      experimentationTips: 'Experimentation Tips',
      tryContradictoryTag: 'Try contradictory tag combinations: "classical" + "electronic", "dark" + "happy". Or change only the tags with the same lyrics — to hear how the same words sound in different musical worlds. Tags and lyrics are two independent axes that you can freely combine.'
    },
    guidePersona: {
      developingIdeas: 'Challenge',
      whatAnswersHereNot: 'On this page, the system prompt withholds bare command execution and first-turn media generation: a deliberately resistant chatbot counters claims with factual questions, objections, and cultural references.',
      howDoesWork: 'Procedure',
      startDialog: 'Statement and withdrawal',
      describeWhatHaveMind: 'Participants type into a frameless cursor line at the centre of the screen and press Enter to send a claim or observation. The platform displays replies one paragraph at a time (synced to speech or at reading pace) and replaces earlier paragraphs so only the final paragraph stays on screen without scrollback, while the server retains the full dialogue for the session.',
      negotiate: 'Argument and counter-question',
      youCanDisagreeRedirect: 'Participants defend, sharpen or revise their position across turns and can ask the chatbot to summarise the earlier exchange.',
      generation: 'Model-triggered media generation',
      whenMachineDecidesDialog: 'Only when an idea convinces the chatbot and it outputs a generation marker in its reply does the platform generate an image, video, sound, music piece, or 3D object in a medium of the chatbot\'s choosing from the prompt formulated by the chatbot. Clicking or holding the floating element shows that prompt, model and AI marking on the back, where media can be kept in Favorites and dragged onto Flow or Together.',
      whyNotTool: 'Objection and justification',
      conventionalAiImageGeneration: 'On Challenge, the system instruction withholds immediate command execution so artistic positions and unspoken assumptions are tested against concrete objections.',
    },
    guideTraining: {
      theLoraTrainingStudio: 'The LoRA Training Studio lets you train custom image models – directly in the platform, without external tools. LoRA (Low-Rank Adaptation) is a technique that fine-tunes an existing image generation model (here: Stable Diffusion 3.5 Large) with your own images, without retraining the entire model.',
      uploadImages: 'Upload your images',
      youUploadSetOwn: 'You upload a set of your own images – e.g. drawings, photos, or collages. These images define what the model should learn: a specific visual quality, a material, a handwriting.',
      startTraining: 'Start training',
      trainingTakes13: 'Training takes 1–3 hours depending on the number of images. During training, image generation is blocked as the GPU is fully utilized.',
      useModel: 'Use your model',
      theTrainedLoraModel: 'The trained LoRA model is written to the server as a file. A training made in a course is entered into the LoRA register with its trigger word and its model, released to that course; a training made outside a course is entered into the register in the settings (tab “LoRAs”) before it is offered anywhere. On the working surface “Flow”, the net sign opens the released LoRAs: a chosen one lies on the table as a tile, and lying in the zone it goes with the next picture under the model that carries it, with its trigger word in front of the prompt.',
      whyDoesMatter: 'Purpose of training',
      generativeImageModelsClosed: 'Generative image models are closed systems: they are trained by large companies on massive datasets that are neither visible nor controllable by individuals. Even experts cannot easily train these models – the costs, data, and hardware far exceed individual capabilities.',
      loraOpensCrackHere: 'LoRA opens a crack here: it makes it possible to bring your own aesthetic and artistic perspectives into an existing model – e.g. real-world experiences like photos of school buildings, your own drawings, or material studies (without people, of course). This way, learners can not only work with the model, but also have a say in what it "sees" and generates.',
      atSameTimeBecomes: 'At the same time, it becomes visible how training data shapes a model\'s "worldview" – and how limited or biased it can be. The question of what a model was trained on fundamentally determines what it can generate.'
    },
    principles: {
      heading: 'Principles',
      intro: 'Two pedagogical and artistic principles apply across all five work areas of ATELIER.',
      integrationTitle: 'Pedagogical integration',
      integrationBody: 'On ATELIER, generative AI systems are treated neither as neutral tools for making finished products nor as speaking counterparts endowed with understanding. In creative and inquiry-based practice, they are interrogated as culturally shaped media apparatuses whose training data, statistical patterns, defaults, and interfaces co-shape processes of perception and creation as well as aesthetic decisions. The platform aims to make this entanglement of human practice and machine pre-selection visible and negotiable through concrete material, and thereby to serve as part of pedagogical and artistic processes, though not necessarily as their center.',
      complexityTitle: 'Not hiding complexity, but making it manageable',
      complexityBody: 'The familiar standard interfaces of commercial AI services, designed for rapid consumption, are nowhere to be found on this platform. Our aim is not to conceal the enormous complexity of generative AI, but on the contrary to make it tangible to the senses and critically workable. The effortlessness of the apps offered to us for using AI conceals the inner logics of a technology whose many problematic aspects, along with certain idiosyncratic potentials, remain hidden behind their interfaces. Effortlessness is a sales strategy packaged as user-friendliness. In everyday private, professional, and educational life, it quickly leads us to hand over our judgment and creativity to an extremely powerful technology we do not understand. By contrast, ATELIER seeks to make complexity pedagogically accessible and manageable.',
      provenanceTitle: 'Traceable procedures and visible provenance',
      provenanceBody: 'Model names, queue load, measured GPU power draw on local models, estimated CO₂ figures, intermediate stages, and provenance records are transparently accessible on the platform. By default, stored media, SVG, and generated code files carry machine-readable disclosure under Article 50 of Regulation (EU) 2024/1689 (or the “_ai_generated” filename suffix where format metadata is unavailable).',
      areasTitle: 'Five work areas',
      areasIntro: 'Five icons in the header open the five work areas, each documented under its matching tab above:',
      areaTogether: 'Together: a three-column planning and workshop desk with an integrated AI agent, plan cards, evidence cards, and a workshop journal.',
      areaPersona: 'Testing ideas: a minimal dialogue space with a deliberately resistant chatbot that refuses bare commands, counters ideas with its own aesthetic standards, and generates media only when convinced.',
      areaFlow: 'Flow: an open studio workspace on which a movable active zone determines which placed elements enter a run and Prompt Interception separates initial prompt and stance.',
      areaLatentLab: 'Latent Lab: an interactive overview map and comparative and mechanistic instruments in thematic groups.',
      areaCanvas: 'Canvas Workflow: a modular experimental system for wiring individual modules into custom apparatus arrangements, parallel comparisons, and criteria-guided feedback loops.',
    },
    welcome: {
      whatUcdcaeAiLab: 'Platform',
      theUcdcaeAiLab: 'ATELIER is the pedagogical and artistic experimentation platform of the UNESCO Chair in Digital Culture and Arts in Education at Friedrich-Alexander-Universität Erlangen-Nürnberg for cultural and aesthetic media education.',
      whyPlatform: 'Purpose',
      generativeAiModelsPowerful: 'ATELIER supports artistic and investigative work with generative models across text, image, sound, video, 3D and code. Intermediate stages, side-by-side model comparisons and system instructions are transparently accessible so groups can trace how language and media models rewrite, weight and convert inputs.',
      culturalSensitivityBiases: 'Cultural conditioning and biases',
      aCentralProjectGoal: 'A core focus of the project is the critical study of cultural, social and linguistic biases in generative models. Because training corpora reflect historical and societal asymmetries, the platform provides comparison and benchmark instruments with which groups test default images, omissions and stereotypes on concrete material.',
      theProject: 'Project',
      aiTransformingSocietyWorld: 'In this research and development project, researchers and practitioners examine the conditions, possibilities and limits of generative procedures in diversity-sensitive fields of arts and cultural education.',
      aParticipatoryDesignProcess: 'Developed over two years with educators and practice partners, the open-source platform is freely available to non-commercial educational institutions and implements artistic and pedagogical principles in its workflows and interfaces.',
      moreInformation: 'More information: ',
      team: 'Team',
      projectLead: 'Project lead',
      instituteEducation: 'Institute of Education',
      chairEducationFocusCulture: 'Chair of Education with Focus on Culture and Aesthetic Education',
      researchAssociate: 'Research associate',
      instituteEducation2: 'Institute of Education',
      chairEducationFocusCulture2: 'Chair of Education with Focus on Culture and Aesthetic Education',
      funded: 'Funding',
      contact: 'Contact',
      askTrShyDirectly: 'Users can ask questions about the open page via Help in the header; contact by email: ',
    },
    workshop: {
      heading: 'Course management and operation',
      coursesTitle: 'Courses and seat codes',
      coursesBody: 'In the course leader area, educators create a course, select Kids, Youth or the installation default, and generate between 1 and 100 anonymous five-character seat codes. Participants sign in under the “Seat” tab using a device code without personal accounts or names; on the course page, educators can copy, print or project all codes in fullscreen view.',
      datesTitle: 'Scheduled access',
      datesBody: 'Course leaders request single or recurring class dates, which administrators approve under Settings → Scheduling. Seat codes work only during approved windows: automatically at the start time under “Autostart”, or manually once the course leader clicks “Open access”.',
      favoritesTitle: 'Course favorites',
      favoritesBody: 'Clicking the star icon (“Keep”) stores a result privately under “Mine” in the bottom favorites bar as a personal workspace clipboard, scoped to the active course or “Own use”. Clicking “Share with course” beside the star or on an own tile publishes that kept item under “All” for every seat and educator in the course, and clicking it again stops sharing while keeping the item under “Mine”. Clicking a tile opens it, and dragging moves kept items directly onto Flow and Together; saved favorites persist across code replacements and 24-hour research-data cleanup.',
      safetyTitle: 'Safety levels',
      safetyIntro: 'On the server, safety checks cover three areas: prohibited symbols (§ 86a StGB), personal names (GDPR) and age-appropriate content. Administrators set the installation default; course leaders can set a stricter level for a course, never a looser one.',
      levelKids: 'Kids',
      levelYouth: 'Youth',
      allFiltersActive86a: 'All checks active: § 86a StGB, local GDPR name check, kids content rules and visual output inspection.',
      allFiltersActive86a2: 'All checks active: § 86a StGB, local GDPR name check, youth content rules and visual output inspection.',
      adults: 'Adults',
      t86aGdprActiveNo: '§ 86a StGB and local GDPR name check active; youth content and visual output filters off.',
      research: 'Research',
      noFiltersActiveExclusively: 'All safety filters off. Permitted exclusively for authorised research institutions under LICENSE.md § 3(e); operators must never make unfiltered outputs accessible to children, youth or course participants.',
      theGdprCheckPersonal: 'The personal-name check always runs on the local server before any external API call.',
      importantLlmBasedSafety: 'Automated classifiers and language-model checks cannot catch every harmful output and may block harmless inputs; technical filters do not replace active pedagogical supervision by the course leader.',
      voiceTitle: 'Synthetic voice',
      thisPlatformCanSpeak: 'This platform can speak, and what speaks is not a person. The model behind it offers ten preset voices; what is heard is always a mixture of several of them, and the mixture changes from sentence to sentence. No mixture has a name, none is a character, and none of them is a self this platform could claim. Reading and hearing run together: a sentence is finished being read at the moment it is finished being spoken.',
      voiceSwitch: 'Via the speaker icon at the top right of the header (beside the language switcher), users switch speech output on and off.',
      lanTitle: 'Local network operation',
      lanBody: 'Institutions can run the server entirely within their own LAN or WLAN on port 17801 without external tunnel accounts. Sign-in works over plain HTTP; for browser features requiring a secure context (microphone recording and clipboard copy), the installation guide documents local HTTPS termination via Caddy.',
      llmConfiguration: 'Language-model routing',
      theLanguageModelsUsed: 'Administrators configure language-model providers in Settings:',
      localModelsFullData: 'Local open-weight models on the institution’s GPU (full local data control)',
      externalCloudProvidersMore: 'External API providers grouped by model family from smallest to strongest tier',
      gdprCompliantOptionsMistral: 'EU-hosted endpoints with documented GDPR status',
      installationOperation: 'Installation and maintenance',
      theUcdcaeAiLab2: 'A self-hosted ATELIER server runs the Flask DevServer, Vue frontend, ComfyUI, local GPU workers and safety classifiers on Linux with an NVIDIA Blackwell GPU.',
      theUseAiCoding: 'System administrators should follow docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md',
      bothInitialInstallation: 'for initial setup, local TLS certificates and updates.',
      contact: 'Contact',
      forQuestionsAboutUse: 'For questions about use in educational contexts:',
      forLicenseInquiriesCommercial: 'For license inquiries, commercial requests and authorizations:',
    },
    title: 'Documentation & Guide',
    modelRoles: {
      image_generation_name: 'Image generation',
      image_generation_process: 'The selected image model computes a raster image from the English target prompt (and, in image-to-image runs, from the source image) via text encoders, denoising loop and decoder.',
      image_generation_differences: 'Depending on the selected model and training corpus, differences emerge in composition, surface smoothing, in-image text rendering, cultural defaults, and the copyright and licensing status of the training data.',
      video_3d_generation_name: 'Video and 3D generation',
      video_3d_generation_process: 'The selected model computes a temporal frame sequence in latent video space or a three-dimensional geometry and texture mesh from a prompt or starting image.',
      video_3d_generation_differences: 'Across systems, differences appear in motion physics, temporal coherence across frames, mesh density, and GPU memory and runtime demands.',
      audio_music_generation_name: 'Sound and music generation',
      audio_music_generation_process: 'The selected sound or music model generates an audio track from a text description, lyrics and style tags, or an image input via latent diffusion or flow matching.',
      audio_music_generation_differences: 'Systems differ in whether they produce soundscapes and sound effects, structured musical pieces with vocals, or image-synchronised audio, and in how strongly Western pop and studio conventions shape the output.',
      speech_synthesis_name: 'Speech synthesis',
      speech_synthesis_process: 'The selected speech synthesis system converts written text into spoken phonetic sequences, vocal timbre and sentence prosody.',
      speech_synthesis_differences: 'Across rule-based formant synthesis, sentence-chunked flow matching and cross-sentence diffusion synthesis, differences emerge in naturalness, parameter versus verbal control, and the reproduction of vocal role stereotypes.',
      code_media_generation_name: 'Code-based media generation',
      code_media_generation_process: 'A language model writes executable source code for p5.js (interactive graphics) or Tone.js (algorithmic sound synthesis) that runs directly in the browser.',
      code_media_generation_differences: 'Here, the configured coding language model determines syntactic validity, geometric and sonic complexity, and algorithmic design idioms.',
      prompt_interception_name: 'Prompt interception',
      prompt_interception_process: 'The selected language model rewrites the entered prompt under the active perspective\'s system instruction before translation and media generation run.',
      prompt_interception_differences: 'Depending on model size, training corpus and provider safety alignment, variations appear in conceptual precision, stylistic register, multilinguality, and the threshold at which prompts are softened or refused.',
      dialogue_and_system_prompt_name: 'Dialogue and system prompt',
      dialogue_and_system_prompt_process: 'Under the active system prompt and temperature setting, the selected language model computes conversational text replies turn by turn.',
      dialogue_and_system_prompt_differences: 'Between compact local models and large cloud systems, differences appear in argumentative depth, cultural framing, adherence to system instructions, rhetorical conventions and refusal behaviour.',
      vision_and_media_reading_name: 'Image and media reading',
      vision_and_media_reading_process: 'A vision-language or audio-analysis model reads the supplied media file under the selected reading frame and outputs a text description or feature list.',
      vision_and_media_reading_differences: 'Across models, differences appear in observational density, cultural naming of motifs, hallucination tendency on ambiguous details, and the boundary between description and interpretation.',
      internal_probe_name: 'Internal representation measurement',
      internal_probe_process: 'The instrument reads directly from the internal layers, token boundaries or initial token probabilities of a locally loaded model how inputs are segmented, weighted or steered.',
      internal_probe_differences: 'Open local weights permit direct inspection and steering of vocabulary segmentation, layer activations and stereotypical coreference patterns across model scales and generations.',
      translation_and_safety_name: 'Translation and safety check',
      translation_and_safety_process: 'Upstream and downstream translation and safety models translate non-English prompts into English for downstream generators and check inputs and outputs against the active course safety level.',
      translation_and_safety_differences: 'Translation models can smooth idiomatic nuance, while safety classifiers differ in false-positive rates and in how sharply they separate artistic inquiry from prohibited content.',
    },
    modelFamilies: {
      qwen_llm_name: 'Qwen language and vision-language models',
      qwen_llm_architecture: 'Autoregressive decoder-transformer family comprising dense models (1.7B to 72.7B), mixture-of-experts models (up to 397B), vision-language variants (Qwen3-VL) and a 151,669-token multilingual vocabulary.',
      qwen_llm_purpose: 'Built as a finely stepped model series spanning single-GPU local models to large cloud systems for multilingual text generation, instruction following and image reading (Qwen Team 2024 to 2026).',
      qwen_llm_effects: 'Within a single family, ATELIER makes parameter scaling (1.7B to 2400B), five consecutive training generations (Qwen 1.5 to 3.5 in Bias Research 1 and 2) and four vision-language scales (Qwen3-VL 2B to 32B) directly comparable.',
      qwen_llm_sources: 'Multilingual web, book and code corpora (up to 36 trillion tokens in Qwen 3); individual source lists and creator consent are not published.',
      gemini_name: 'Gemini (2.5 to 4)',
      gemini_architecture: 'Closed, natively multimodal transformer and mixture-of-experts models for text, image and long-context processing across stepped capability tiers (Flash, Hydrogen, Neon, Argon, Carbon, Pro).',
      gemini_purpose: 'Built as a cloud model series for complex reasoning, long contexts and multimodal tasks, stepped from low-latency tiers to the flagship Argon and Carbon tiers (Google DeepMind 2025/2026).',
      gemini_effects: 'Compared with compact local models, the upper tiers exhibit strong instruction and structural fidelity while operating under closed safety alignments and undisclosed parameter counts.',
      gemini_sources: 'Multilingual web, text, code, image, audio and video corpora per Google model cards; exact composition and consent status are not published.',
      gemma_name: 'Gemma (2 to 4)',
      gemma_architecture: 'Compact open-weights decoder-transformer family (2B to 30.7B parameters), incorporating vision-language capabilities from Gemma 3 and Gemma 4 onward.',
      gemma_purpose: 'Derived from Gemini research for local execution on self-hosted hardware under an open-weights licence (Google DeepMind 2024 to 2026).',
      gemma_effects: 'Enables direct comparison between locally hosted models (in Bias Research, Tokenization and Image Understanding) and closed cloud models from the same maker.',
      gemma_sources: 'Web documents, source code, mathematics and image-text corpora; exact source inventory not published by the maker.',
      mistral_name: 'Mistral, Mixtral, Ministral and Devstral',
      mistral_architecture: 'European decoder-transformer and sparse mixture-of-experts family ranging from 3.8B (Ministral 3) and 24B (Mistral Small, Devstral) up to 1000B parameters (Mistral Large 4).',
      mistral_purpose: 'Developed in France for multilingual European text processing, efficient local deployment (Ministral, Nemo, Small), code generation (Devstral) and large-scale cloud tasks (Mistral AI 2024 to 2026).',
      mistral_effects: 'Compared with US and Chinese models, often exhibits less moralising disclaimer phrasing on contested prompts alongside strong European-language fluency at medium parameter scales.',
      mistral_sources: 'Multilingual web and code corpora; exact corpus breakdown and creator consent are not published.',
      gpt_name: 'GPT series and gpt-oss',
      gpt_architecture: 'Autoregressive and mixture-of-experts language models spanning GPT-3.5 (2023) to GPT-6 Sol (2026), alongside the 117B open-weights model gpt-oss-120b.',
      gpt_purpose: 'Built as a widely deployed reference series for conversational assistance, instruction following, coding and multimodal text tasks (OpenAI 2023 to 2026).',
      gpt_effects: 'Through widespread adoption, defines many users\' baseline expectation of AI prose (structured bullet lists, hedged framing) and serves in comparisons as a historical baseline from 2023 to 2026.',
      gpt_sources: 'Publicly available internet data, licensed third-party corpora and human-feedback training data; individual sources not published.',
      claude_name: 'Claude (4.1 to 5.5)',
      claude_architecture: 'Closed transformer language models organised into three capability tiers per generation (Haiku, Sonnet, Opus) with undisclosed parameter counts.',
      claude_purpose: 'Developed with an emphasis on nuanced writing, code analysis and principle-guided safety alignment (Constitutional AI, Anthropic 2025/2026).',
      claude_effects: 'In prompt interception and system-prompt comparisons, displays strong stylistic coherence alongside pronounced normative refusals or reframings on sensitive role instructions.',
      claude_sources: 'Public web data up to the cutoff date, licensed datasets and internally generated dialogue data; individual sources not published.',
      llama_name: 'Llama (3.1 to 4) and Llama Guard',
      llama_architecture: 'Open-weights transformer family spanning compact 1B/3B models, dense 70B variants and the 402B mixture-of-experts model Llama 4 Maverick.',
      llama_purpose: 'Built as a widely adaptable base and instruction-tuned series with downloadable weights under a custom community licence, complemented by the Llama Guard 3 safety classifier (Meta 2024/2025).',
      llama_effects: 'Serves at smaller scales (Llama 3.2 3B) as a fast local benchmark for tokenization and bias probing, and via Llama Guard 3 as a local safety classifier in Stage 3.',
      llama_sources: 'Publicly available online sources (up to 30 trillion tokens); individual sources and creator consent not published.',
      deepseek_name: 'DeepSeek (V3, R1, V4 Pro)',
      deepseek_architecture: 'Large sparse mixture-of-experts transformers (671B to 1600B total parameters) using Multi-Head Latent Attention and downloadable weights.',
      deepseek_purpose: 'Built for compute-efficient training of very large open-weights models and explicit multi-step reasoning chains in DeepSeek R1 (DeepSeek 2024 to 2026).',
      deepseek_effects: 'In language-model comparisons, highlights both the parity of open-weights frontier models with US cloud systems and topic-specific omissions tied to Chinese regulatory constraints.',
      deepseek_sources: 'Multilingual web, mathematics and code corpora (14.8T+ tokens); individual source inventory not published.',
      glm_name: 'GLM (4.5 to 5.3)',
      glm_architecture: 'Large mixture-of-experts language models (355B to 753B parameters) with published weights originating from the Tsinghua/Zhipu research lineage.',
      glm_purpose: 'Built for bilingual and international text, tool-use and coding tasks in the 300B+ open-weights tier (Z.ai 2025/2026).',
      glm_effects: 'In prompt interception and system-prompt comparisons, contrasts a very large open-weights model against closed Western systems across European or international hosting routes.',
      glm_sources: 'Multilingual web, domain and code corpora; exact source lists not published.',
      minimax_name: 'MiniMax (01 and M3)',
      minimax_architecture: 'Hybrid mixture-of-experts architecture combining linear attention (Lightning Attention, 428B to 456B parameters) for ultra-long context windows.',
      minimax_purpose: 'Built to process multi-million-token contexts at near-linear compute cost with open weights (MiniMax 2025/2026).',
      minimax_effects: 'Represents an alternative architectural branch alongside standard softmax attention within open-weights model lineups.',
      minimax_sources: 'Multilingual web, book and code corpora; individual sources not published.',
      kimi_name: 'Kimi (K2 and K3)',
      kimi_architecture: 'Ultra-large sparse mixture-of-experts transformers (1000B to 2800B total parameters with a small active subset per token) and open weights.',
      kimi_purpose: 'Built for knowledge-intensive long-context, agentic and writing tasks at the upper bound of published parameter scales (Moonshot AI 2025/2026).',
      kimi_effects: 'Marks the upper parameter pole of open-weights models on ATELIER in contrast to compact local models.',
      kimi_sources: 'Multilingual web, code and domain corpora (15T+ tokens); individual sources not published.',
      olmo_name: 'OLMo 3',
      olmo_architecture: 'Fully open-source decoder transformer (7.3B parameters) with published training corpus, training recipe and intermediate checkpoints.',
      olmo_purpose: 'Developed by the non-profit Allen Institute for AI as a scientifically auditable language model with openly published weights, code and training data (Ai2 2025).',
      olmo_effects: 'In Bias Research and local comparisons, tests whether disclosed training corpora yield different or weaker social biases than closed industrial datasets.',
      olmo_sources: 'Dolma / OLMo mix of public web archives (Common Crawl), academic papers (peS2o), Wikipedia, public-domain books and open-source code.',
      apertus_name: 'Apertus',
      apertus_architecture: 'Fully open multilingual decoder transformer (8B parameters) developed by the Swiss AI academic initiative (ETH Zurich and EPFL).',
      apertus_purpose: 'Built as a public European research model with disclosed training data, broad multilinguality (over 1,000 languages) and compliance with robots.txt opt-outs during web crawling (ETH Zurich & EPFL 2025).',
      apertus_effects: 'Stands in local comparison lineups as a European academic reference model with documented data provenance alongside commercial open-weights peers of equal scale.',
      apertus_sources: 'Published multilingual mixture of public web texts respecting machine-readable crawl opt-outs, open scholarly texts and source code.',
      smollm_name: 'SmolLM3',
      smollm_architecture: 'Compact, fully open decoder transformer (3B parameters, micro class) with a published training mix and optional reasoning mode.',
      smollm_purpose: 'Built as a reproducible small-scale model with open weights and published training-data composition for modest local hardware (Hugging Face 2025).',
      smollm_effects: 'At the 3B lower scale boundary, demonstrates both how much linguistic structure fits into a few gigabytes of memory and where world knowledge and lower-resource languages thin out.',
      smollm_sources: 'Published corpus mixture (FineWeb-Edu, FineMath, Stack-Edu and related public web and code archives, ~11T tokens).',
      granite_name: 'Granite 3.1',
      granite_architecture: 'Compact decoder transformer (2.5B parameters) with open weights under the Apache-2.0 licence.',
      granite_purpose: 'Developed by IBM for licence-audited document, summarisation and classification tasks on compact local infrastructure (IBM 2024).',
      granite_effects: 'In micro-model comparisons, tends toward terse, business-like phrasing with limited literary or artistic stylistic range.',
      granite_sources: 'Governance-screened web, code and domain corpora per maker documentation, without a full public source list.',
      phi_name: 'Phi 3.5 Mini',
      phi_architecture: 'Compact decoder transformer (3.8B parameters) using a comparatively small ~32,000-token vocabulary.',
      phi_purpose: 'Built to test heavy training on filtered web data and synthetic textbook-style corpora at a compact 3.8B parameter scale (Microsoft 2024).',
      phi_effects: 'In the Tokenizer instrument, Phi 3.5\'s smaller vocabulary produces noticeably finer fragmentation on non-English words than newer multilingual models.',
      phi_sources: 'Filtered public web data and LLM-generated synthetic educational texts (3.4T tokens); individual sources not published.',
      nemotron_name: 'Nemotron Nano',
      nemotron_architecture: 'Hybrid Mamba-2 transformer (8.89B parameters) combining state-space layers with classical attention blocks.',
      nemotron_purpose: 'Built for high single-GPU throughput by combining state-space sequence layers with targeted distillation (NVIDIA 2025).',
      nemotron_effects: 'Represents a hybrid state-space/transformer architecture in the 9B class within local probing lineups (Bias Research 1 and 2, Representation Engineering).',
      nemotron_sources: 'Curated web, code, mathematics and synthetic instruction corpora; full source list not published.',
      eurollm_name: 'EuroLLM',
      eurollm_architecture: 'Compact multilingual decoder transformer (1.7B parameters) with a 128,000-token vocabulary tailored to all official European Union languages.',
      eurollm_purpose: 'Developed by a European research and industry consortium to represent smaller and medium-sized European languages alongside English (Martins et al. 2024).',
      eurollm_effects: 'Despite its minimal 1.7B parameter count, provides balanced tokenization and coverage across European languages compared with English-centric micro models.',
      eurollm_sources: 'Multilingual web archives, parallel corpora (Europarl, OPUS), Wikipedia and scholarly texts across 35 languages (4T tokens).',
      stable_diffusion_name: 'Stable Diffusion (1.5, XL, 3.5 Large and Turbo)',
      stable_diffusion_architecture: 'Evolutionary series of latent image generators from a single-CLIP UNet (SD 1.5, 0.86B) through a dual-CLIP UNet (SDXL, 3.5B) to a Rectified Flow MMDiT with three encoders CLIP-L, CLIP-G and T5-XXL (SD 3.5 Large, 8.1B).',
      stable_diffusion_purpose: 'Built to make high-resolution image synthesis tractable in compressed latent space on local hardware (Rombach et al. 2022) and across three generations to advance resolution (Podell et al. 2023), prompt adherence and in-image typography (Esser et al. 2024).',
      stable_diffusion_effects: 'Across three generations (2022 to 2024), reveals which cultural stereotypes and visual conventions from web image-caption pairs persist despite architectural shifts; SD 3.5 Large also serves as the open backbone for all Diffusion Lab and LoRA interventions.',
      stable_diffusion_sources: 'LAION web image-caption collections in SD 1.5; curated web and synthetically captioned image datasets without published source lists or creator consent in SDXL and SD 3.5.',
      commoncanvas_name: 'CommonCanvas',
      commoncanvas_architecture: 'Latent UNet diffusion model sharing the exact architecture and parameter scale of SDXL (3.5B parameters), paired with CLIP ViT-L/14 and OpenCLIP ViT-bigG/14.',
      commoncanvas_purpose: 'Built as a scientific proof that a high-resolution image model trained solely on openly licensed Creative Commons photographs (CommonCatalog, roughly 70M images) can match models trained on uncurated web scrapes (Gokaslan et al. 2023).',
      commoncanvas_effects: 'Compared directly against SDXL under an identical network architecture, it makes visible which motifs, art styles and commercial aesthetics stem from copyrighted web scrapes and are absent or altered in a pure Creative Commons corpus.',
      commoncanvas_sources: 'CommonCatalog (~70M Creative Commons-licensed photographs with synthetic captions; general CC reuse licence rather than AI-specific opt-in).',
      flux_name: 'FLUX (2 and 3 Image Klein)',
      flux_architecture: 'Rectified-flow image transformers that encode prompts directly through a multilingual vision-language model (VLM / Qwen3-VL-4B).',
      flux_purpose: 'Developed in Freiburg for precise spatial composition, reliable in-image typography and multi-reference visual conditioning (Black Forest Labs 2025/2026).',
      flux_effects: 'Follows complex spatial relations and non-English terms more closely than CLIP-based models thanks to its VLM encoder, while often gravitating toward a polished commercial-photography look.',
      flux_sources: 'Large-scale image and text corpora; source lists and creator consent not published by the maker.',
      qwen_image_name: 'Qwen Image (2511 Multi and Image Edit)',
      qwen_image_architecture: 'Multimodal diffusion transformer (~20B parameters) tightly coupled to a Qwen vision-language backbone for instruction-guided image editing and multi-image composition.',
      qwen_image_purpose: 'Built for targeted image edits, multi-image subject composition and bilingual text rendering while preserving unedited image regions (Alibaba Qwen Team 2025).',
      qwen_image_effects: 'In image-to-image tasks, performs more object-specific edits than global noise-strength img2img while carrying distinct Chinese and international training priors.',
      qwen_image_sources: 'Image-text and image-editing pairs; exact source lists and consent status not published.',
      gpt_image_name: 'GPT-Image-1',
      gpt_image_architecture: 'Closed cloud image generator combining multimodal autoregressive token modelling with diffusion decoding and an undisclosed parameter count.',
      gpt_image_purpose: 'Built for strict adherence to multi-constraint prompts, layout instructions and world-knowledge references via an external cloud API (OpenAI 2025).',
      gpt_image_effects: 'Executes multi-part instructions reliably, while transmitting prompts to external US servers, offering no deterministic seed and applying opaque provider content filters.',
      gpt_image_sources: 'Public and licensed image-text corpora; exact sources and creator consent not published.',
      wan_video_name: 'Wan 2.2 Video',
      wan_video_architecture: 'Mixture-of-experts video diffusion transformer (~27B total parameters, 14B active per denoising step) with a 3D VAE for text-to-video and image-to-video.',
      wan_video_purpose: 'Built as an open-weights video generator splitting early motion layout and late detail refinement across two specialised denoising experts (Wan-AI / Alibaba 2025).',
      wan_video_effects: 'Produces short video clips on local GPUs with pronounced camera motion and cinematic lighting conventions at substantial VRAM and energy cost per clip.',
      wan_video_sources: 'Large-scale video and image corpora with synthetic captions; individual sources not published.',
      ltx_video_name: 'LTX Video',
      ltx_video_architecture: 'High-compression video diffusion transformer (~13B parameters) co-designing its spatiotemporal VAE and DiT for fast single-GPU generation.',
      ltx_video_purpose: 'Built for low-latency local video generation suited to iterative drafting (HaCohen et al. / Lightricks 2025).',
      ltx_video_effects: 'Generates substantially faster than larger MoE video models while exhibiting more frequent morphing and compression artefacts on rapid motion.',
      ltx_video_sources: 'Public and licensed video datasets; exact source inventory not published.',
      hunyuan3d_name: 'Hunyuan3D 2',
      hunyuan3d_architecture: 'Two-stage 3D generation pipeline (~2.4B parameters total) pairing a 1.1B flow-matching shape generator with a 1.3B multi-view texture synthesis model.',
      hunyuan3d_purpose: 'Built for local generation of textured 3D meshes (GLB) from single-object prompts or reference views (Tencent Hunyuan3D Team 2025).',
      hunyuan3d_effects: 'Handles isolated objects and sculptural forms well while collapsing multi-object scenes, fine lettering or transparent materials into solid shells.',
      hunyuan3d_sources: '3D asset collections (including Objaverse-class repositories) and synthetic multi-view renders; exact source list not published.',
      trellis2_name: 'TRELLIS.2',
      trellis2_architecture: 'Three-stage flow-matching 3D model (4B parameters total, ~1.3B each for sparse structure, geometry and PBR material) over a 16-fold compressing sparse 3D VAE (O-Voxel) conditioned via DINOv3-L.',
      trellis2_purpose: 'Built for direct image-to-3D generation of textured meshes (GLB) with physically based rendering (PBR) material attributes (base colour, metallic, roughness and opacity), including open surfaces and enclosed interior structures (Xiang et al. 2025).',
      trellis2_effects: 'Generally maintains coherent shape and texture on the side unseen in the input image while occasionally leaving small mesh holes, blurring details finer than the voxel size and forming backs or headwear inaccurately on human figures; without preference alignment, output style directly reflects the training data.',
      trellis2_sources: '737,962 PBR-textured 3D assets (from 976,736 shapes) from TexVerse, Objaverse-XL (Sketchfab, GitHub), ABO and HSSD filtered from aesthetic score 4.5 upward (Xiang et al. 2025, Table 6); creator consent undocumented and filtered asset list not yet published; DINOv3-L image encoder under Meta DINOv3 License.',
      stable_audio_name: 'Stable Audio 3',
      stable_audio_architecture: 'Rectified-flow diffusion transformer (~1.4B parameters) operating on 44.1 kHz stereo autoencoder latents with a T5-based text encoder.',
      stable_audio_purpose: 'Built for fast local synthesis of instrumental music cues, ambient textures and sound effects from English text descriptions (Stability AI 2025/2026).',
      stable_audio_effects: 'Produces no intelligible sung lyrics; in Latent Audio Synth and ImageBind Guidance, its continuous conditioning and latent space serves as the substrate for semantic sound axes.',
      stable_audio_sources: 'Licensed music and sound-effect libraries (including AudioSparx and Freesound collections per Stability model documentation).',
      heartmula_name: 'HeartMuLa',
      heartmula_architecture: 'Open-weights music generation model (~3B parameters) combining flow matching and the MuLa audio codec, conditioned on lyrics and style tags.',
      heartmula_purpose: 'Built for multilingual song generation with verse-chorus structure, vocals and genre tags under the Apache-2.0 licence (HeartMuLa Research 2025/2026).',
      heartmula_effects: 'Unlike Stable Audio 3, HeartMuLa synthesises melodic vocals from supplied lyrics while strongly gravitating toward mainstream pop and genre conventions.',
      heartmula_sources: 'Large-scale music and vocal recordings; exact source lists and rightsholder consent not published.',
      crossmodal_audio_name: 'Crossmodal image-sound models (MMAudio & ImageBind)',
      crossmodal_audio_architecture: 'Two contrasting image-to-sound coupling architectures: jointly trained multimodal flow matching (MMAudio v2) versus inference-time score guidance through a six-modality joint embedding space (ImageBind Huge).',
      crossmodal_audio_purpose: 'MMAudio was built for direct synchronised foley and image-to-audio synthesis (Cheng et al. 2025), whereas ImageBind aligns six modalities in one shared embedding space using image-paired data (Girdhar et al. 2023).',
      crossmodal_audio_effects: 'On ATELIER, the pair contrasts a generator natively trained on visual-audio pairs (concrete motif foley) against inference-time guidance pulling an ongoing audio diffusion run toward an image embedding.',
      crossmodal_audio_sources: 'Public research datasets (AudioSet, VGGSound, WavCaps, Freesound for MMAudio; web image pairs and AudioSet/SUN/Ego4D for ImageBind).',
      speech_synthesis_systems_name: 'Speech synthesis systems (eSpeak NG, Supertonic 3, VoxCPM2)',
      speech_synthesis_systems_architecture: 'Three paradigms of speech synthesis: untrained rule-based formant synthesis (eSpeak NG, 1995), sentence-chunked flow matching with voice mixing (Supertonic 3, 99M) and cross-sentence diffusion-autoregressive synthesis (VoxCPM2, 2B).',
      speech_synthesis_systems_purpose: 'Grouped to contrast deterministic acoustic rules with zero voice recordings, linear mixing across ten fixed voice vectors, and free-text vocal direction inside the utterance itself (Duddington/Dunn 1995/2015; Supertone 2026; OpenBMB 2026).',
      speech_synthesis_systems_effects: 'eSpeak NG exposes pitch and rate with zero affect; Supertonic 3 cuts long passages at sentence boundaries without cross-cut prosody memory (and voices the platform via a 55/45 mix); VoxCPM2 carries prosody across sentences while turning verbal role descriptions directly into learned vocal stereotypes.',
      speech_synthesis_systems_sources: 'eSpeak NG: handwritten rules with zero recordings; Supertonic 3 and VoxCPM2: multilingual speech corpora (over 2M hours in VoxCPM2) without published source inventories.',
      specialized_encoders_readers_name: 'Specialised tokenizers, text-image encoders and audio readers',
      specialized_encoders_readers_architecture: 'Specialised segmentation, embedding and audio-analysis models powering the Tokenizer instrument and the multi-step audio analysis chain in Re-enactment.',
      specialized_encoders_readers_purpose: 'Deployed to expose subword segmentation (XLM-RoBERTa, CLIP) and machine listening (audio captioning, lyric transcription, style tagging) as distinct translation and loss stages.',
      specialized_encoders_readers_effects: 'CLIP truncates prompts strictly at 77 tokens; XLM-RoBERTa segments 100 languages via SentencePiece; in Re-enactment, audio readers bottleneck rich recordings into text and tag descriptions prior to re-synthesis.',
      specialized_encoders_readers_sources: 'CommonCrawl-100 (XLM-RoBERTa), 400M web image-text pairs (CLIP) and public audio and music research corpora.',
    },
    modelVariants: {
      qwen3_vl_2b_note: 'Multimodal vision-language model with a dedicated vision encoder for direct image reading.',
      qwen3_vl_4b_note: 'Multimodal vision-language model with a dedicated vision encoder for direct image reading.',
      qwen3_vl_8b_note: 'Multimodal vision-language model with a dedicated vision encoder for direct image reading.',
      qwen3_vl_32b_note: 'Multimodal vision-language model with a dedicated vision encoder for direct image reading.',
      devstral_24b_note: 'Specialised coding language model for software and script generation (including p5.js and Tone.js).',
      gpt_oss_120b_note: 'Open-weights mixture-of-experts model (Apache-2.0, 117B parameters) contrasting with the closed cloud models of the GPT series.',
      llama_guard3_1b_note: 'Specialised safety classification model that checks inputs and outputs against hazard categories S1 through S13.',
      deepseek_r1_0528_note: 'Variant trained via reinforcement learning to produce explicit intermediate reasoning chains.',
      sd15_note: 'Early 2022 reference generation (512 px, single CLIP ViT-L/14 encoder with 77-token window); compositionally rougher and less smoothed than later generations.',
      sdxl_note: 'Second generation (2023, 1024 px, dual CLIP encoders); direct architectural baseline for comparing training corpora against CommonCanvas XL C.',
      sd35_large_note: 'Primary backbone of the Diffusion and LoRA Labs (2024, 8.1B MMDiT plus CLIP-L, CLIP-G and T5-XXL, 25 steps).',
      sd35_large_turbo_note: 'Adversarial Diffusion Distillation variant of SD 3.5 Large compressed to 4 denoising steps while retaining the identical triple text encoders.',
      flux2_note: 'Large 32B image transformer (~56B total with VLM encoder, 2025) for text-to-image and image-to-image.',
      flux3_note: 'Distilled 5.6B image transformer (2026) using Qwen3-VL-4B-Instruct as text encoder with multi-reference support.',
      qwen_2511_multi_note: 'Multi-reference and editing configuration for compositional image transformations on local GPU.',
      wan22_t2v_video_fast_note: 'Accelerated text-to-video configuration (FP8 with step-distillation LoRA).',
      wan22_i2v_video_note: 'Image-to-video configuration that animates a supplied starting image across time.',
      stableaudio_open_note: 'General sound and texture configuration (also the backbone of Latent Audio Synth and ImageBind Guidance).',
      stableaudio_music_note: 'Compact variant tuned for instrumental musical structures.',
      stableaudio_sfx_note: 'Variant tuned for discrete sound effects, foley and ambient acoustics.',
      mmaudio_large_44k_v2_note: 'Jointly trained 44.1 kHz multimodal flow-matching generator powering the MMAudio instrument.',
      imagebind_huge_note: 'Multimodal encoder (Meta AI) used in ImageBind Guidance to steer Stable Audio 3 denoising steps toward an input image.',
      espeak_standard_note: 'Rule-based CPU formant synthesis across ten platform languages; no neural network, no training data and nobody recorded.',
      supertonic_standard_note: 'Non-autoregressive 99M ONNX model with ten linearly mixable voices; the platform voice always runs as a 55/45 mixture.',
      voxcpm_standard_note: 'Tokenizer-free 2B diffusion-autoregressive model (OpenBMB) whose voice characteristics are prompted verbally inside the utterance.',
      xlm_roberta_base_note: '100-language multilingual reference tokenizer (250,002 tokens) in the Tokenizer instrument.',
      clip_vit_large_patch14_note: 'Image-text encoder (49,408 tokens, hard 77-token window) used in SD 1.5, SDXL, CommonCanvas and SD 3.5.',
      midashenglm_7b_note: 'Audio-language model providing open-ended sound and music descriptions in step 1 of Re-enactment.',
      hearttranscriptor_note: 'Transcription model specialised in recognising sung lyrics and vocal lines in Re-enactment.',
      muq_mulan_note: 'Joint music-text embedding model ranking musical style and mood descriptors in Re-enactment.',
      clap_music_speech_note: 'Contrastive audio-text encoder (LAION) distinguishing speech, sound effects and music in Re-enactment.',
    },
  },
  direct: {
    surrealizationLabel: 'Surrealization',
    styleLabel: 'Choose a surrealization style',
    stylePlaceholder: 'Choose a style...',
    emptyState: 'Your surrealized image will appear here'
  },
  imageTransform: {
    uploadMode: 'Upload',
    sketchMode: 'Sketch',
  },
  textTransform: {
    audioPlayerHint: 'Click Play to start the music',
    audioPlayerError: 'Error:',
  },
  training: {
    clearVramFailed: 'Failed to clear VRAM',
    story: 'This is about extending the image model Stable Diffusion 3.5. The model itself cannot be changed, but a LoRA model can be added to it: what is learned is not the model again but a small number of additional values, which shift the output towards your images as soon as your trigger word stands in the prompt. Before training, a captioning model inspects every uploaded image and writes down what it recognises. What this model recognised therefore helps determine what is learned.',
    purpose: 'Three things can be learned here: to curate — to assemble a series from your own material and to give aesthetic reasons for the selection as well as for the exclusions, under conditions of scarcity. To sound out the dimensions of responsibility in that selection. First towards the image material: it is processed into something that is no longer an image. Everything depicted is taken out of its context and processed into a small piece of a large statistical collection of numbers. Second towards the training energy: the reason we train a LoRA should be able to justify the energy it consumes. And to understand in practice what is fixed in a large image model and what can be attached to it: does the model learn style or content, and does it learn what was defined beforehand, or something else?',
    filesDeleted: 'Project files deleted.',
    deleteFailed: 'Failed to delete files.',
    confirmDelete: 'Delete all data of the project “{project}”? This cannot be undone.',
    errors: {
      upload: 'The upload did not reach the server: {m}',
      describe: 'The images could not be described ({m}). The training run describes them itself.',
      run: 'The training run stopped: {m}',
      stop: 'The stop signal did not reach the server: {m}',
      delete: 'The files could not be deleted: {m}',
    },
    referencesTitle: 'Research References',
    info: {
      limitationDuration: 'Training takes 1-3 hours',
      limitationBlocking: 'Blocks image generation during training',
      setupTitle: 'Training setup',
      setupRepeats: 'Repeats × epochs',
      setupRank: 'Rank (dim / alpha)',
      setupLearningRate: 'Learning rate',
      setupOptimizer: 'Optimizer',
      setupResolution: 'Resolution, buckets',
      setupTextEncoder: 'Text encoder',
      setupTextEncoderOn: 'trained along',
      setupTextEncoderOff: 'left untouched',
      setupBatch: 'Batch size',
      setupCheckpoints: 'Intermediate states',
      setupCheckpointsEvery: 'every {n} epochs',
      runCostTitle: 'Cost per run',
      runCost: '{hoursMin}–{hoursMax} hours of the GPU. At this GPU\'s {watts} W limit that is roughly {kwhMin}–{kwhMax} kWh and {co2Min}–{co2Max} g CO₂ ({factor} g/kWh, German grid). {factor} g/kWh is this platform\'s rounded working value between the Umweltbundesamt\'s figures for 2024, 353 g CO₂/kWh and 414 g CO₂e/kWh with the upstream chain. A single tree would need {treeMin}–{treeMax} days to take up that amount. (Ask yourselves how many trees it takes to absorb the CO₂ that training a whole model produces!) An estimate.',
    },
    captions: {
      hint: 'A model wrote these. What stands here is what the training reads — correct it if it got your images wrong.',
      running: 'Describing your images … {done} of {total}',
      waiting: 'waiting to be described',
      failed: 'no answer for this image — write it yourself, or leave it and only the trigger word is used',
      withheld: 'the safety check withheld what the model wrote about this image — write it yourself, or leave it and only the trigger word is used',
      redoAll: 'Describe all again',
    },
    placeholders: {
      projectName: 'e.g. Our School Building',
      triggerWords: 'e.g. our_school_building, schoolyard, classroom'
    },
    labels: {
      projectName: 'Project Name',
      triggerWords: 'Trigger Words',
      triggerHelp: 'Comma-separated tags. First = primary trigger, rest = additional tags per image.',
      images: 'Training Images (10–50 recommended)',
      dropZone: 'Click or drop images here',
      imagesSelected: '{count} images selected',
      logs: 'Training Logs',
      waiting: 'Waiting for training to start...'
    },
    buttons: {
      start: 'Start Training',
      stop: 'Stop',
      inProgress: 'Training in Progress...',
      delete: 'Delete Project Files (GDPR)',
      cancel: 'Cancel'
    },
    vram: {
      title: 'GPU VRAM Check',
      checking: 'Checking VRAM...',
      used: 'used',
      free: 'free',
      notEnough: 'Not enough free VRAM for training (need {gb} GB).',
      clearQuestion: 'Clear VRAM to continue?',
      enough: 'Enough VRAM available for training.',
      clearing: 'Clearing VRAM...',
      newFree: 'New free',
      clearBtn: 'Clear ComfyUI + LLM VRAM',
      cardTooSmall: 'The graphics card is too small for the training (needs {gb} GB, has {total} GB).',
      runCost: 'This run: ~{kwhMin}–{kwhMax} kWh, ~{co2Min}–{co2Max} g CO₂. A single tree would need ~{treeMin}–{treeMax} days to take up that amount.'
    }
  },
  safetyBlocked: {
    vlm: 'Your prompt was fine, but the generated image was flagged as unsuitable by an image analysis AI. This can happen \u2014 image generation is not always predictable. Just try again, every generation is different!',
    video: 'Your prompt was fine, but the generated video was flagged as unsuitable by a video analysis AI. This can happen \u2014 video generation is not always predictable. Just try again, every generation is different!',
    para86a: 'Your prompt was blocked because it contains symbols or terms that are prohibited under German law (\u00A786a StGB). This rule protects us all from hate and violence. Try a different topic!',
    dsgvo: 'Your prompt was blocked because it contains something that looks like a person\'s name. This is protected by the General Data Protection Regulation (GDPR). Use descriptions like \"a girl\" or \"an old man\" instead of names.',
    kids: 'Your prompt was blocked by the child safety filter. Some terms are not suitable for children because they can be scary or disturbing. Try describing your idea with friendlier words!',
    youth: 'Your prompt was blocked by the youth protection filter. Some content is not suitable for teenagers either. Try rephrasing your idea!',
    generic: 'Your prompt was blocked by the safety system. The system protects you from unsuitable content. Try a different wording!',
    inputImage: 'The uploaded image was flagged as unsuitable by an image analysis AI. Please use a different image.',
    vlmSaw: 'The image AI saw',
    noticeTitle: 'Safety notice',
    systemUnavailable: 'The safety check could not be completed because of a technical fault. Your input is NOT the cause — nothing you made was rated as a problem. Please try again in a moment, and tell your course instructor if it happens again.',
    uploadFailed: 'The image could not be uploaded because of a technical fault. Another attempt is possible.',
    suggestionLoading: 'Hang on, a suggestion is coming...',
    suggestionError: 'No suggestion could be generated right now. Just try again with different words!'
  },
  codeSandbox: {
    framePlay: '▶️ Play',
    frameStop: '⏹️ Stop',
    run: 'Run',
    playing: 'Playing',
    stopped: 'Stopped',
  },
  x2xFlow: {
    note: 'Write a prompt into the prompt box, for example, drag the box into the circle, and press \u25B9 Start.',
    promptCardLabel: 'PROMPT',
    story: 'Here you have a working surface. This is about artistic work with (or without) the tools of this platform. Bring ideas together, whether text, image, sound, or several of each. Lay them side by side, combine them, keep working on them.',
    purpose: 'Two things can be learned here: to choose, to judge and to decide how and by what means to go on, and so to shape an artistic process. And that AI can be part of creative work without standing at its centre — that it is interesting not to let one AI dictate what you may enter and what happens then.',
    inspectCode: 'Open the code',
    safetyLabel: 'Checked',
    sourceInspect: 'A source a perspective looked up while it was reading',
    sourceWhy: 'Reason',
    sourcePerspective: 'Looked up by',
    sourceSearched: 'Searched for',
    sourceLanguage: 'Wikipedia language',
    sourceArticle: 'Article',
    sourceNotFound: 'Nothing was found under this term',
    sourceText: 'Opening summary — this text was already part of the reading',
    checkSymbols: 'Banned symbols',
    checkContent: 'Content check',
    modelUnavailable: 'Not installed, or its backend is not answering',
    // SUPPLIED WORDING, translated: the German original stands verbatim in
    // WORK_ORDERS.md (WO-2026-09-23-A). The provider's name is filled in
    // from the configuration (WO-2026-09-26-P).
    accountMissing: 'No {provider} account or no credits available',
    mCode: 'Code',
    flowTag: 'the flow is the interface',
    modeTitle: 'Flow',
    openHint: 'click a node to open it · click beside it to close',
    nIdea: 'your idea',
    nContext: 'context / rules',
    nInterception: 'interception',
    nSafety: 'check + translate',
    nMedium: 'medium + model',
    nGen: 'generation',
    nOutput: 'output',
    dIdea: 'What do you want to make? The first of the two prompts.',
    dInterception: 'A language model rereads your idea through the context — a pedagogical interception, not prompt polishing.',
    dSafety: 'Before generation, the intercepted prompt is safety-checked and translated to English.',
    dMedium: 'The medium your idea already implies — lit here, the model resolved automatically. Steer it through the prompt.',
    dGen: 'The chosen model turns the intercepted prompt into media.',
    dOutput: 'The result of the flow.',
    transform: 'intercept',
    run: 'generate',
    running: 'running…',
    cancel: 'cancel',
    interceptionPh: 'the intercepted prompt appears here — editable',
    safetyIdle: 'Nothing checked yet — this station works during generation.',
    adapting: 'adapting to the medium…',
    analyzing: 'reading the material…',
    runGesture: 'hold to stop a run',
    holdToStop: 'hold to stop',
    // Second half of the hover of a medium glyph, after the medium's name.
    holdChooseModel: 'Hold: choose model',
    stopping: 'stopping\u2026',
    stopped: 'Stopped.',
    // Under the start triangle, once a run has sent a prompt.
    hoverShowsPrompt: 'Hover: show prompt',
    chainOrder: 'perspective {n} in the chain',
    safetyRunning: 'checking and translating…',
    safetyPassed: 'checked',
    safetyTranslated: 'translated to English',
    blocked: 'blocked by the safety check',
    queuePos: 'queue position: {n}',
    queueWaitSeconds: 'about {seconds} s to go',
    queueWaitMinutes: 'about {minutes} min to go',
    queueWaitShortS: '~{n} s',
    queueWaitShortMin: '~{n} min',
    queueWaitHours: 'about {hours} h {minutes} min to go',
    queueWaitHoursOnly: 'about {hours} h to go',
    queueWaitShortH: '~{h} h {m} min',
    queueWaitShortHOnly: '~{h} h',
    durS: '{n} s',
    durMin: '{n} min',
    durH: '{h} h {m} min',
    durHOnly: '{h} h',
    needInterception: 'intercept your idea first',
    needModel: 'choose a medium and model first',
    errNoMedia: 'no media in the response',
    errAnalyze: 'the material could not be read',
    mText: 'text',
    mImage: 'image',
    mVideo: 'video',
    mSound: 'sound',
    paramRatio: 'Aspect ratio',
    paramSize: 'Resolution',
    paramSeconds: 'Duration',
    paramLikeImage: 'as the image',
    paramByPrompt: 'by prompt',
    paramInSeconds: '{n} s',
    paramUpToSeconds: 'up to {n} s',
    paramPrevious: '{name}: previous value',
    paramNext: '{name}: next value',
    m3d: '3d',
    prefilterNote: 'quick keyword reading; a small local model refines it live, like the safety check',
    mediumColTitle: 'taking shape as',
    bringMaterial: 'add material',
    bringText: 'text',
    bringImage: 'image',
    bringSketch: 'sketch',
    bringDocument: 'document',
    surplusHint: 'not used for this generation',
    // Hover of a LoRA in the circle that the chosen model does not load,
    // on its disc and on its "?"; {models} are the models that carry it.
    loraNotUsable: 'Not usable with the chosen model. Usable with: {models}',
    readIntoWordsHint: 'read into words for this generation',
    perspectivesHint: 'Use perspectives to shape, alter, and question your ideas',
    // Hover of the sign beside the plus: what lies behind it.
    perspectiveSignHint: 'instructions by which the prompt is changed',
    perspectiveClear: 'remove perspective',
    perspectiveLabel: 'Perspective',
    perspectiveWritePh: 'Write it yourself: what should shape, alter, or question the idea?',
    perspectiveNamePh: 'name this perspective',
    perspectiveNameHint: 'the name it is saved under',
    perspectiveKeep: 'Save',
    perspectiveKeepAgain: 'Save',
    perspectiveKept: 'saved',
    perspectiveKeepHint: 'save this perspective under your account: it is here again next time, and a run then records that it was yours that ran',
    perspectiveSaveAsNew: 'Save as new',
    perspectiveSaveAsNewHint: 'save this wording as a second perspective of its own, leaving the one it came from as it is',
    perspectiveNameNeeded: 'Give it a name first.',
    perspectiveNameTaken: 'That name is taken. Choose another.',
    // The LoRA sign, the third free fixture, and the tiles it lays on the table
    // (2026-09-21). A LoRA is an adapter trained over an image model; the
    // register (Settings → LoRAs) says who is offered which, under which model.
    // Hover of the LoRA sign on the surface: what a LoRA is.
    loraSignHint: 'an additional small model that changes the output',
    loraGroupPlatform: 'Platform',
    loraGroupCourse: 'Course · {course}',
    loraGroupOwn: 'Own trainings',
    // The kinds the register sorts the adapters by, on the chooser's ring. A
    // kind the register holds and this list has no word for is shown on the
    // ring as the register wrote it.
    loraCategories: {
      photography: 'Photography',
    },
    loraLoading: 'reading the register …',
    loraNone: 'no LoRA released to this session',
    loraAbsent: 'file absent: {file}',
    loraClear: 'remove LoRA',
    loraLabel: 'LoRA',
    loraStrength: 'Strength',
    loraTrigger: 'Trigger',
    // The gear, the surface's fourth free fixture, and the one action it holds.
    // The last result in the output station stays when the canvas is cleared:
    // clearing removes the material, and the result is the product.
    surfaceSettings: 'Surface settings',
    canvasClear: 'Clear canvas',
    canvasClearConfirm: 'Clear the canvas? Everything lying on it goes: the material, the perspectives, the LoRAs. The last result stays.',
    canvasClearConfirmYes: 'Clear canvas',
    addText: 'add text',
    addImage: 'add image',
    addSketch: 'sketch',
    addDocument: 'add document (PDF)',
    sketchClose: 'close',
    inspect: 'click: full size, with its back side',
    flipToBack: 'Turn the card',
    soundMore: 'click & hold for more info',
    backOriginalLabel: 'Original prompt',
    backInterceptedLabel: 'Interception result',
    backAdaptedLabel: 'Adaption result',
    openSketch: 'click: open the sketch — read it, change it, run it again',
    inspectClose: 'close',
    resize: 'drag to resize',
    choiceDropped: '{picked} not feasible here — {used} chosen automatically',
    errImageFailed: 'this image could not be uploaded — remove it and add it again',
    errObjectView: 'No picture could be taken of the 3D object: {cause}',
    inspect3d: 'click to turn the model',
    scene3d: {
      open: 'Edit by hand',
      openHint: 'The 3D models, pictures and videos in the circle together in one scene',
      move: 'Move',
      turn: 'Turn',
      size: 'Size',
      light: 'Light',
      tools: 'Tools',
      view: 'View',
      objects: 'Objects',
      measures: 'Measures',
      library: 'Library',
      mode: '3D studio',
      modeHint: 'The prompt is split into single objects, which are put together in the 3D studio. Pictures, videos and 3D models in the circle stand there as objects.',
      wanted: 'Build list',
      listEmpty: 'A prompt or a message that names several objects becomes a list here.',
      description: 'Description',
      amount: 'Number',
      source: 'Source',
      strike: 'Strike from the list',
      addOne: 'Add an object',
      bringOne: 'Bring into the scene',
      bringAll: 'Bring in all {n}',
      listed: 'On the build list: {names}',
      allThere: 'What the message names is in the scene or on the build list already.',
      namesNone: 'The prompt names no object.',
      makeFailed: '“{name}” did not come about: {cause}',
      controls: 'Controls',
      count: '{n} objects',
      several: 'Select several',
      solid: 'Solid objects',
      duplicate: 'Duplicate',
      toFloor: 'Put on the floor',
      remove: 'Delete',
      hide: 'Hide',
      show: 'Show',
      name: 'Name',
      position: 'Position',
      rotation: 'Rotation',
      dimensions: 'Dimensions',
      proportions: 'Keep proportions',
      steps: 'Steps of 5 cm and 15°',
      ownAxes: 'Axes of the object',
      zoomIn: 'Zoom in',
      zoomOut: 'Zoom out',
      showAll: 'Show all',
      showSelected: 'Show the selection',
      views: 'Views',
      from: {
        front: 'Front',
        back: 'Back',
        left: 'Left',
        right: 'Right',
        top: 'Top',
      },
      keys: {
        turnView: 'Turn the view',
        panView: 'Shift the view',
        zoom: 'Zoom',
        select: 'Select',
        selectAll: 'Select all',
        upDown: 'Up and down',
        drag: 'drag, one finger',
        dragRight: 'swipe with two fingers, drag with the right button, arrow keys with nothing selected',
        wheel: 'wheel, pinch',
        films: 'Play and pause videos',
        click: 'click, again for a part',
        shiftClick: 'Shift and click',
      },
      about: {
        wanted: 'The objects a prompt or a message names, one by one, to be changed and brought in.',
        objects: 'Everything in the scene by its name, to select it or to hide it.',
        library: 'Ready-made objects and grounds. Click one or drag it into the scene.',
        measures: 'Name, position, rotation and size of the selected object in numbers.',
        move: 'Pull at the arrows or the squares to move the selected object.',
        turn: 'Pull at the rings to turn the selected object.',
        size: 'Pull at the cubes to make the selected object larger or smaller.',
        several: 'Every click takes an object into the selection or out of it again.',
        solid: 'Objects stop at one another and at the floor. Switched off, they can be pushed into one another.',
        toFloor: 'Puts the selected object on the floor, or on what lies flat there, such as a carpet.',
        favorite: 'Puts the selected object into the favorites. From there it can be dragged into any scene.',
        light: 'Direction and height of the sun, and cloud cover. Clouds scatter the light: shadows become soft and the light even.',
        camera: 'Focal length and camera path: the camera travels through kept views. The travel can be played in the window and laid on the table as a video.',
        viewAsCard: 'Lays the view on the table as a picture.',
        render: 'The 3D program Blender computes a picture of the view with exact shadows and reflections. It then lies on the table.',
        blendFile: 'Saves the scene as a file for the 3D program Blender. A camera path goes along as an animation, which Blender renders as a video.',
        panView: 'While the hand is on, a drag shifts the view. Without the hand: swipe with two fingers, drag with the right mouse button, or hold Shift and drag.',
        showAll: 'Brings the whole scene into the picture.',
        showSelected: 'Brings the selected object into the picture.',
        views: 'Fixed directions: from the front, the back, the left, the right and from above.',
        controls: 'All gestures and keys.',
      },
      lightDirection: 'Direction',
      lightHeight: 'Height',
      lightCloud: 'Cloud cover',
      camera: 'Camera',
      lens: 'Focal length',
      mm: '{n} mm',
      travel: 'Camera path',
      stop: 'View {n}',
      addStop: 'Keep this view',
      removeStop: 'Remove',
      travelHint: 'The camera travels through two or more kept views, one after the other.',
      travelSeconds: 'Duration',
      seconds: '{n} s',
      playTravel: 'Play',
      stopTravel: 'Stop',
      filmTravel: 'Save as video',
      cancelFilm: 'Cancel',
      filming: 'Video {n} %',
      filmNone: 'This browser cannot write a video.',
      filmFailed: 'The video was not laid on the table: {cause}',
      filmSending: 'Upload and check',
      viewAsCard: 'View as picture card',
      render: 'Render with Blender',
      blendFile: 'Save as Blender file',
      undo: 'Undo',
      redo: 'Redo',
      deselect: 'Deselect',
      messagePlaceholder: 'What is to change?',
      send: 'Send',
      noModel: 'No language model is set for this dialogue (Settings, “{role}”). Objects can be moved, turned and sized by hand.',
      noStage: 'This browser shows no 3D scene (WebGL is missing).',
      cardFailed: '“{name}” could not be opened: {cause}',
      keepFailed: 'The scene was not kept: {cause}. Close the window again to try once more.',
      starFailed: '“{name}” was not added to the favorites: {cause}',
      viewFailed: 'The view could not be laid on the table.',
      renderFailed: 'The scene was not rendered: {cause}',
      blendFailed: 'The Blender file was not made: {cause}',
      reduced: 'changed for the browser',
      pieceGone: 'The object this was about is no longer in the scene.',
      notInLibrary: 'The library could not be reached: {cause}',
      nothingToUndo: 'There is no change to take back.',
      unnamed: '3D model',
      flat: {
        image: 'Picture',
        video: 'Video',
      },
      dropHere: 'Drag 3D objects, pictures and videos here from the favorites.',
      unshelve: 'Remove from the library',
      search: 'Search',
      nothingFound: 'Nothing found',
      play: 'Play the videos',
      pause: 'Pause the videos',
      cm: '{n} cm',
      m: '{n} m',
      did: {
        byHand: 'by hand: {did}',
        moved: 'moved {far}',
        turned: 'turned {n}°',
        sized: 'size {n} %',
        sizedEach: 'width {w} %, height {h} %, depth {d} %',
        added: 'from the library · {from}',
        laid: 'as the ground',
        kept: 'from the favorites · {from}',
        built: 'newly built · {by}',
        generated: 'generated · {by}',
        newParts: 'new: {parts}',
        otherParts: 'changed: {parts}',
        withoutParts: 'removed: {parts}',
        copied: 'copy of: {of}',
        named: 'renamed: {name}',
        putOn: 'put on: {on}',
        beside: {
          left: 'to the left of: {of}',
          right: 'to the right of: {of}',
          front: 'in front of: {of}',
          behind: 'behind: {of}',
        },
        removed: 'removed',
        lit: 'direction {direction}°, height {height}°, cloud cover {cloud} %',
        stopAdded: 'view {n} kept, {lens} mm',
        stopRemoved: 'view {n} removed',
        timed: 'duration {n} s',
        takenBack: 'taken back: {did}',
        nothing: 'unchanged',
      },
      folders: {
        ground: 'Ground',
        people: 'People',
        adults: 'Adults',
        children: 'Children',
        work: 'People at work',
        fantasy: 'Fantasy figures',
        aids: 'Mobility and vision aids',
        clothes: 'Clothes and bags',
        animals: 'Animals',
        mammals: 'Mammals',
        birds: 'Birds',
        reptiles: 'Reptiles and frogs',
        sea: 'Sea animals',
        insects: 'Insects, spiders, snails',
        plants: 'Plants',
        trees: 'Trees',
        shrubs: 'Shrubs and grass',
        flowers: 'Flowers',
        potted: 'Pots and houseplants',
        crops: 'Vegetables, grain, mushrooms',
        landscape: 'Landscape',
        rocks: 'Rocks and stones',
        wood: 'Dead wood',
        camp: 'Camp and paths',
        buildings: 'Buildings and street',
        houses: 'Houses',
        farm: 'Farm, mills, water',
        temples: 'Temples, churches, mosques',
        parts: 'Gates, fences, bridges',
        street: 'Street',
        vehicles: 'Vehicles',
        road: 'Cars and tractors',
        bikes: 'Bicycles and motorcycles',
        carts: 'Carts and carriages',
        air: 'Aircraft',
        rail: 'Railway',
        water: 'Boats and ships',
        furniture: 'Furniture',
        chairs: 'Chairs and armchairs',
        stools: 'Stools and benches',
        sofas: 'Sofas and beds',
        tables: 'Tables',
        storage: 'Cupboards and shelves',
        lamps: 'Lamps',
        kitchen: 'Kitchen and food',
        cooking: 'Cooking',
        tableware: 'Tableware',
        food: 'Food',
        cleaning: 'Cleaning',
        decor: 'Decoration and art',
        pictures: 'Pictures and mirrors',
        statues: 'Sculptures',
        vases: 'Vases',
        music: 'Musical instruments',
        devices: 'Devices',
        audio: 'Music and sound',
        screens: 'Cameras and screens',
        clocks: 'Clocks',
        science: 'Laboratory and measuring',
        appliances: 'Other devices',
        school: 'School and office',
        play: 'Play and sport',
        tools: 'Tools',
        hand: 'Hand tools',
        machines: 'Machines',
        garden: 'Garden tools and ladders',
        containers: 'Containers',
        boxes: 'Boxes and baskets',
        barrels: 'Barrels and canisters',
      },
      things: {
        plain_floor: 'Smooth floor',
        ground_grass: 'Grass',
        ground_meadow: 'Sparse meadow',
        ground_moss_rock: 'Moss and rock',
        ground_forest: 'Forest floor',
        ground_leaves: 'Autumn leaves',
        ground_earth: 'Earth',
        ground_field: 'Ploughed field',
        ground_sand: 'Sand',
        ground_beach: 'Beach',
        ground_pebbles: 'Pebbles',
        ground_snow: 'Snow',
        ground_water: 'Water',
        ground_asphalt: 'Asphalt',
        ground_concrete: 'Concrete',
        ground_cobblestone: 'Cobblestones',
        ground_paving: 'Paving stones',
        ground_slabs: 'Paving slabs',
        ground_boards: 'Floorboards',
        ground_parquet: 'Herringbone parquet',
        ground_tiles: 'Tiles',
        cat_walking: 'Cat, walking',
        cat_sleeping: 'Cat asleep on a blanket',
        cat_cushion: 'Cat asleep on a cushion',
        boxer_dog: 'Boxer',
        terrier: 'Terrier',
        rabbit: 'Rabbit',
        house_mouse: 'Mouse',
        fox_lying: 'Fox, lying',
        tiger: 'Tiger',
        elephant: 'Elephant',
        rhino: 'Rhinoceros',
        hippo: 'Hippopotamus',
        giraffe: 'Giraffe',
        zebra: 'Zebra',
        stag: 'Stag',
        macaque: 'Macaque',
        wild_boar: 'Wild boar',
        bat: 'Bat',
        alpaca: 'Alpaca',
        crow: 'Crow',
        seagull: 'Seagull',
        macaw: 'Macaw',
        snowy_owl: 'Snowy owl',
        little_penguin: 'Little penguin',
        peacock: 'Peacock',
        hummingbird: 'Hummingbird',
        kingfisher: 'Kingfisher',
        woodpecker: 'Woodpecker',
        tanager: 'Red bird on a branch',
        eagle_flying: 'Eagle, flying',
        hen_brown: 'Brown hen',
        hen_white: 'White hen',
        rooster: 'Rooster',
        duck_female: 'Duck',
        duck_male: 'Drake',
        goose_grey: 'Grey goose',
        goose_white: 'White goose',
        sparrow: 'Sparrow',
        bull: 'Bull',
        cow_black: 'Cow, black and white',
        cow_brown: 'Cow, brown and white',
        camel_one_hump: 'Dromedary',
        camel_two_humps: 'Bactrian camel',
        roe_deer: 'Roe deer, grazing',
        beagle: 'Beagle',
        shepherd_dog: 'German shepherd',
        donkey: 'Donkey',
        goat_brown: 'Brown goat',
        goat_white: 'White goat',
        horse_brown: 'Dark brown horse',
        horse_saddled: 'Horse with a saddle',
        horse_light: 'Light brown horse',
        pig: 'Pig',
        sheep: 'Sheep',
        sea_turtle: 'Sea turtle',
        pond_turtle: 'Pond turtle',
        tortoise: 'Star tortoise',
        giant_tortoise: 'Giant tortoise',
        house_gecko: 'Gecko',
        agama: 'Agama',
        tree_frog: 'Orange frog',
        green_tree_frog: 'Green tree frog',
        alligator: 'Alligator',
        blue_whale: 'Blue whale',
        right_whale: 'Right whale',
        dolphin: 'Dolphin',
        blacktip_shark: 'Blacktip shark',
        hammerhead: 'Hammerhead shark',
        sturgeon: 'Sturgeon',
        king_crab: 'King crab',
        clownfish: 'Clownfish',
        goldfish: 'Goldfish',
        seahorse: 'Seahorse',
        starfish: 'Orange starfish',
        sea_star: 'White starfish',
        conch: 'Large sea snail shell',
        murex: 'Spiny sea snail shell',
        parrotfish: 'Parrotfish',
        ladybird: 'Ladybird',
        fritillary: 'Brown butterfly',
        honeybee: 'Bee',
        potato_beetle: 'Potato beetle',
        striped_bug: 'Striped bug',
        tiger_beetle: 'Tiger beetle',
        leaf_beetle: 'Leaf beetle',
        housefly: 'Fly',
        snail: 'Snail on a leaf',
        rhino_beetle: 'Rhinoceros beetle',
        woman_standing: 'Woman in a pink shirt',
        woman_talking: 'Woman talking',
        woman_walking: 'Woman walking',
        woman_headscarf: 'Woman in a headscarf',
        woman_sitting: 'Woman, seated',
        woman_waving: 'Woman with raised arms',
        woman_cardigan: 'Woman in a cardigan',
        woman_listening: 'Woman in a dress',
        woman_blue_jacket: 'Woman in a blue shirt',
        woman_thinking: 'Woman thinking',
        man_standing: 'Man in a striped shirt',
        man_walking: 'Man walking',
        man_talking: 'Man in a denim jacket',
        man_sitting: 'Man, seated',
        man_waving: 'Man with raised arms',
        man_long_shirt: 'Man in a long white shirt',
        man_robe: 'Man in a white robe',
        man_red_jacket: 'Man in a red jacket',
        man_pullover: 'Older man',
        man_crouching: 'Man, crouching',
        man_checked_shirt: 'Man in a checked shirt',
        footballer: 'Football player',
        gymnast: 'Woman in sports clothes',
        girl_standing: 'Girl, standing',
        girl_headscarf: 'Girl in a headscarf',
        girl_sitting: 'Girl, seated',
        boy_walking: 'Boy, walking',
        boy_standing: 'Boy, standing',
        boy_sitting: 'Boy, seated',
        cook: 'Cook',
        builder_woman: 'Construction worker with a safety vest',
        builder_man: 'Construction worker in blue',
        gardener: 'Gardener',
        firefighter: 'Firefighter',
        doctor_woman: 'Doctor',
        nurse_man: 'Nurse',
        paramedic: 'Paramedic',
        office_woman: 'Woman in a suit',
        office_man: 'Man in a suit',
        pilot_woman: 'Pilot',
        craftsman: 'Craftsman',
        wooden_house: 'Wooden house with a porch',
        wooden_house_shed: 'Wooden house with an annex',
        stone_farmhouse: 'Stone farmhouse',
        brick_townhouse: 'Brick town house',
        city_corner_house: 'Corner house, wide',
        corner_house_narrow: 'Corner house, narrow',
        plaster_house: 'Plastered house',
        family_house: 'Family house',
        thatched_house: 'Round thatched house',
        panel_block: 'Block of flats',
        high_rise: 'High-rise',
        kyoto_house: 'Town house, Kyoto',
        minka: 'Three farmhouses, Japan',
        desert_house: 'Flat-roofed house of pale stone',
        mud_hut: 'Round clay house',
        yurt: 'Yurt',
        tipi: 'Tipi',
        city_flats: 'House with fire escapes',
        garage_block: 'Workshop building',
        wooden_cabin: 'Wooden cabin',
        american_house: 'Long wooden house',
        farm_house_white: 'White farmhouse',
        shanty: 'Shack of corrugated iron',
        barn: 'Barn',
        sheep_shed: 'Sheep shed',
        chicken_coop: 'Chicken coop',
        corrugated_hut: 'Hall with a round roof',
        windmill: 'White windmill',
        windmill_brick: 'Brick windmill on a meadow',
        wind_pump: 'Wind pump',
        wind_turbine: 'Wind turbine',
        water_tower: 'Wooden water tower',
        byzantine_church: 'Byzantine church, Greece',
        village_church: 'Village church, Spain',
        wooden_church: 'Wooden church',
        mosque: 'Mosque with a square minaret',
        mosque_domes: 'Mosque with a large dome',
        brick_mosque: 'Brick mosque, Bangladesh',
        pagoda: 'Pagoda, China',
        shrine: 'Shrine, Japan',
        japanese_temple: 'Temple hall, Japan',
        torii: 'Torii gate',
        greek_temple: 'Ancient temple',
        maya_pyramid: 'Maya pyramid, Chichén Itzá',
        indian_temples: 'Three temple towers, India',
        bell_tower: 'Bell tower, Japan',
        stone_bridge: 'Stone bridge',
        red_bridge: 'Red arched bridge',
        stairs_street: 'Wide stairs',
        spiral_stairs: 'Spiral stairs',
        wooden_fence: 'Rail fence, rough',
        branch_fence: 'Fence of branches',
        country_fence: 'Pasture fence',
        plank_fence: 'Plank fence',
        picket_fence: 'Green picket fence',
        wooden_gate: 'Wooden gate with a roof',
        stone_lantern: 'Stone lantern, Japan',
        well: 'Well with a wooden roof',
        well_stone: 'Well with ivy',
        petrol_station: 'Old petrol station with a barn',
        stone_fountain: 'Fountain with figures',
        park_bench: 'Park bench',
        bus_stop: 'Bus stop, Kyoto',
        bus_shelter: 'Bus shelter',
        street_lamp: 'Street lamp with four lights',
        street_lamp_small: 'Gas lantern',
        paper_lantern_post: 'Lantern post, Japan',
        traffic_light: 'Traffic light',
        phone_box: 'Telephone box, London',
        picnic_table: 'Picnic table with benches',
        street_litter_bin: 'Metal dustbin',
        coffee_cart: 'Coffee stand on wheels',
        shopping_trolley: 'Shopping trolley',
        beetle_car: 'Small car, light blue (Beetle)',
        trabant: 'Small car, beige (Trabant)',
        minivan: 'White minivan',
        farm_truck: 'Old pickup truck',
        lada: 'Red saloon car (Lada)',
        triumph: 'White saloon car, 1970s',
        modern_car: 'Electric car',
        old_truck: 'Flatbed truck, 1930s',
        tractor_trailer: 'Tractor with a trailer',
        tractor_red: 'Small red tractor',
        tractor_old: 'Old tractor',
        ambulance: 'Ambulance, Germany',
        ambulance_yellow: 'Yellow ambulance',
        digger: 'Excavator',
        backhoe: 'Backhoe loader',
        dumper: 'Mining truck',
        forklift: 'Forklift',
        city_bike: 'Bicycle with a basket',
        old_bike: 'Old bicycle',
        racing_bike: 'Racing bike',
        mountain_bike: 'Mountain bike',
        moped: 'Moped',
        scooter_blue: 'Turquoise scooter',
        scooter_red: 'Red scooter',
        motorcycle: 'Motorcycle',
        motorcycle_old: 'Old motorcycle',
        e_scooter: 'E-scooter',
        hay_cart: 'Hay cart',
        hand_cart: 'Two-wheeled cart',
        farm_cart: 'Farm cart',
        fruit_cart: 'Market cart',
        coach: 'Coach',
        covered_wagon: 'Covered wagon',
        painted_wagon: 'Painted caravan',
        steam_locomotive: 'Steam locomotive',
        diesel_locomotive: 'Diesel locomotive',
        shunter: 'Shunting locomotive',
        tram: 'Old tram',
        underground: 'Underground car, London',
        freight_car: 'Freight car',
        rail_track: 'Railway track',
        rowing_boat: 'Rowing boat',
        wooden_boat: 'Blue wooden boat',
        fishing_boat: 'Fishing boat',
        trawler: 'Fishing cutter',
        canoe: 'Canoe',
        outrigger: 'Outrigger boat, Philippines',
        steamboat: 'Lake steamer',
        sailing_ship: 'Three-masted ship',
        longship: 'Viking ship',
        lateen_ship: 'Caravel',
        container_ship: 'Container ship',
        tugboat: 'Tugboat',
        small_plane: 'Small plane',
        airliner: 'Passenger plane, blue and green',
        airliner_white: 'Passenger plane, large',
        propeller_airliner: 'Passenger plane, 1930s',
        helicopter: 'White helicopter',
        helicopter_orange: 'Orange helicopter',
        hot_air_balloon: 'Hot-air balloon',
        coconut_palm: 'Coconut palm',
        coconut_palms: 'Two coconut palms',
        date_palm: 'Date palm',
        pine: 'Pine',
        pine_dark: 'Pine, dense',
        fir: 'Three young firs',
        apple_tree: 'Apple tree',
        island_tree: 'Old broadleaf tree',
        island_tree_low: 'Low broadleaf tree',
        island_tree_wind: 'Tree beside a rock',
        small_tree: 'Young broadleaf tree',
        airy_tree: 'Tree with an open crown',
        plane_tree_autumn: 'Autumn tree',
        baobab: 'Baobab',
        hill_tree: 'Leaning tree',
        bare_tree: 'Bare tree',
        bushes: 'Three bushes',
        red_rose: 'Rose',
        hibiscus: 'Hibiscus in a pot',
        orchid: 'Orchid',
        lilies: 'Lilies',
        maize: 'Maize plant',
        cabbage: 'Cabbage',
        pumpkin: 'Pumpkin',
        fly_agaric: 'Fly agaric',
        coast_rocks: 'Coastal rocks',
        cliff: 'Long cliff',
        land_rocks: 'Reddish rocks',
        rock_face: 'Layered rock',
        wooden_pier: 'Wooden pier',
        tent_green: 'Green tent',
        tent_blue: 'Blue tent',
        slide: 'Slide',
        swing: 'Swing',
        violin: 'Violin',
        cello: 'Cello',
        acoustic_guitar: 'Acoustic guitar',
        electric_guitar: 'Electric guitar',
        banjo: 'Banjo',
        sitar: 'Sitar',
        koto: 'Koto',
        greek_lyre: 'Lyre',
        bow_harp: 'Bow harp',
        concert_harp: 'Harp',
        upright_piano: 'Upright piano',
        grand_piano: 'Grand piano',
        synthesizer: 'Synthesizer',
        trumpet: 'Trumpet',
        saxophone: 'Saxophone',
        drum_kit: 'Drum kit',
        djembe: 'Djembe',
        balafon: 'Balafon',
        hand_drums: 'Two drums, Japan',
        village_drum: 'Drum with sticks',
        nefertiti: 'Nefertiti, Egypt',
        ramesses: 'Ramesses III, Egypt',
        marcus_aurelius: 'Marcus Aurelius, Rome',
        palmyra: 'Woman, Palmyra',
        ganesha: 'Ganesha, India',
        nandi: 'Nandi bull, India',
        temple_lion: 'Guardian lion with moss',
        lion_pedestal: 'Guardian lion, China',
        nio_guardian: 'Temple guardian, Japan',
        fox_shrine: 'Shrine fox, Japan',
        yoruba_mask: 'Yoruba mask, Nigeria',
        headrest: 'Headrest, Africa',
        moche_vessel: 'Vessel with a rider, Peru',
        greek_krater: 'Greek vessel with a lid',
        apothecary_jar: 'Apothecary jar',
        crane_vases: 'Two vases with cranes, Japan',
        vietnam_bottle: 'Bottle vase, Vietnam',
        tea_set: 'Teapot and bowl',
        pizza: 'Pizza',
        raspberry_tart: 'Raspberry tart',
        onigiri: 'Rice balls',
        tamago_sushi: 'Sushi with egg',
        ramen: 'Noodle soup',
        fruit_cake: 'Cake with fruit',
        banana_crate: 'Box of bananas',
        melons: 'Four melons',
        papaya: 'Papaya',
        sweet_potatoes_leaves: 'Sweet potatoes with leaves',
        banana_bread: 'Banana bread',
        sandwich: 'Sandwich',
        garden_gnome: 'Garden gnome',
        wheelchair_01: 'Wheelchair',
        round_spectacles: 'Glasses',
        vintage_crutches_01: 'Crutches',
        fishermans_hat: 'Hat',
        rubber_boots: 'Rubber boots',
        garden_gloves_01: 'Garden gloves',
        life_jacket: 'Life jacket',
        digital_wrist_watch: 'Wristwatch',
        pocket_watch: 'Pocket watch',
        vintage_suitcase: 'Suitcases',
        street_rat: 'Rat',
        lambis_shell: 'Sea shell',
        quiver_tree_01: 'Quiver tree',
        quiver_tree_02: 'Young quiver tree',
        shrub_03: 'Shrubs, yellow-green',
        shrub_04: 'Shrubs with small leaves',
        fern_02: 'Ferns',
        nettle_plant: 'Nettles',
        wild_rooibos_bush: 'Rooibos bushes',
        dandelion_01: 'Dandelions',
        flower_gazania: 'Gazanias',
        flower_empodium: 'Yellow star flowers',
        periwinkle_plant: 'Periwinkle',
        potted_plant_01: 'Potted tree',
        potted_plant_02: 'Potted plant',
        potted_plant_04: 'Succulent in a pot',
        calathea_orbifolia_01: 'Calathea',
        anthurium_botany_01: 'Anthurium',
        pachira_aquatica_01: 'Money tree',
        planter_pot_clay: 'Clay pot',
        planter_box_01: 'Planter box',
        planter_box_03: 'Raised bed',
        boulder_01: 'Boulder',
        namaqualand_boulder_03: 'Brown boulder',
        namaqualand_boulder_04: 'Orange boulder',
        namaqualand_boulder_02: 'Rock group',
        rock_moss_set_01: 'Mossy rocks',
        namaqualand_rocks_01: 'Stones',
        rock_face_01: 'Rock face',
        namaqualand_cliff_01: 'Cliff',
        mountainside: 'Mountainside',
        moon_rock_03: 'Moon rock, pointed',
        moon_rock_06: 'Moon rock, round',
        moon_rock_07: 'Moon rock with a hole',
        tree_stump_01: 'Tree stump',
        dead_tree_trunk_02: 'Fallen tree',
        dead_tree_trunk: 'Log',
        dry_branches_medium_01: 'Dry branches',
        stone_fire_pit: 'Fire pit',
        large_castle_door: 'Castle gate',
        large_iron_gate: 'Iron gate',
        rollershutter_door: 'Roller shutters',
        street_lamp_01: 'Street lamp',
        street_lamp_02: 'Wall street lamp',
        fire_hydrant: 'Hydrants',
        korean_public_payphone_01: 'Payphone',
        metal_trash_can: 'Dustbins',
        trashbag: 'Rubbish bag',
        concrete_road_barrier: 'Concrete barrier',
        water_manhole_cover: 'Manhole covers',
        utility_box_02: 'Utility box',
        WetFloorSign_01: 'Wet floor sign',
        standing_chalkboard_01: 'Chalkboard sign',
        covered_car: 'Covered car',
        old_tyre: 'Old tyre',
        dutch_ship_medium: 'Sailing ship',
        lifebuoy: 'Lifebuoy',
        ocean_buoy: 'Buoy',
        SchoolChair_01: 'School chair',
        painted_wooden_chair_01: 'White wooden chair',
        painted_wooden_chair_02: 'Blue wooden chair',
        dining_chair_02: 'Dining chair',
        plastic_monobloc_chair_01: 'Plastic chair',
        chinese_armchair: 'Chinese armchair',
        WoodenChair_01: 'Carved wooden chair',
        Rockingchair_01: 'Rocking chair',
        ArmChair_01: 'Upholstered armchair',
        GreenChair_01: 'Green armchair',
        modern_arm_chair_01: 'Leather armchair',
        gallinera_chair: 'Dark bench chair',
        BarberShopChair_01: "Barber's chair",
        wooden_stool_01: 'Milking stool',
        wooden_stool_02: 'Rustic stool',
        painted_wooden_stool: 'White stool',
        chinese_stool: 'Chinese stool',
        bar_chair_round_01: 'Round stool',
        metal_stool_01: 'Bar stool',
        metal_stool_03: 'Workshop stool',
        folding_wooden_stool: 'Folding stool',
        Ottoman_01: 'Footstool',
        painted_wooden_bench: 'Wooden bench',
        wooden_picnic_table: 'Picnic table',
        outdoor_table_chair_set_01: 'Garden table with chairs',
        Sofa_01: 'Light sofa',
        sofa_02: 'Leather sofa',
        sofa_03: 'Sofa with cushions',
        painted_wooden_sofa: 'Blue wooden sofa',
        chinese_sofa: 'Chinese sofa',
        throw_pillows_01: 'Cushions',
        GothicBed_01: 'Wooden bed',
        old_bed_frame: 'Metal bed frame',
        vintage_day_bed: 'Day bed',
        dining_table: 'Dining table',
        wooden_table_02: 'Wooden table',
        painted_wooden_table: 'Blue table',
        round_wooden_table_01: 'Round table',
        SchoolDesk_01: 'School desk',
        metal_office_desk: 'Office desk',
        CoffeeTable_01: 'Carved coffee table',
        coffee_table_round_01: 'Round coffee table',
        modern_coffee_table_01: 'Modern coffee table',
        industrial_coffee_table: 'Coffee table, metal and wood',
        chinese_tea_table: 'Tea table',
        side_table_01: 'Side table',
        side_table_tall_01: 'Tall side table',
        painted_wooden_nightstand: 'Bedside table',
        ClassicConsole_01: 'Console table',
        drawer_cabinet: 'Shelf with drawers',
        GothicCabinet_01: 'Dark cupboard',
        GothicCommode_01: 'Chest of drawers',
        vintage_cabinet_01: 'Dresser',
        painted_wooden_cabinet: 'White sideboard',
        painted_wooden_cabinet_02: 'Blue dresser',
        modern_wooden_cabinet: 'Modern sideboard',
        chinese_cabinet: 'Chinese cupboard',
        vintage_wooden_drawer_01: 'Card cabinet',
        wooden_bookshelf_worn: 'Bookshelf',
        wooden_display_shelves_01: 'Cube shelf',
        steel_frame_shelves_01: 'Shelf with a steel frame',
        worn_metal_rack: 'Storage rack',
        tool_cart: 'Trolley',
        CoffeeCart_01: 'Coffee trolley',
        Chandelier_01: 'Chandelier',
        Chandelier_03: 'Large chandelier',
        chinese_chandelier: 'Chinese lantern',
        modern_ceiling_lamp_01: 'Ceiling lamp',
        hanging_industrial_lamp: 'Factory lamp',
        desk_lamp_arm_01: 'Desk lamp',
        industrial_pipe_lamp: 'Pipe lamp',
        industrial_wall_lamp: 'Wall lamp',
        lightbulb_01: 'Light bulb',
        brass_candleholders: 'Candlesticks',
        wooden_candlestick: 'Wooden candlestick',
        Lantern_01: 'Storm lantern',
        wooden_lantern_01: 'Wooden lantern',
        brass_diya_lantern: 'Diya lantern',
        vintage_oil_lamp: 'Oil lamp',
        vintage_flashlight: 'Old torch',
        small_plastic_torch: 'Torch',
        electric_stove: 'Cooker',
        vintage_microwave: 'Microwave',
        vintage_electric_kettle: 'Kettle',
        brass_pot_01: 'Pot with a lid',
        brass_pan_01: 'Pan',
        pot_enamel_01: 'Enamel pot',
        ceramic_pot: 'Clay pot with a lid',
        wooden_cutting_board: 'Chopping board',
        wooden_spoon: 'Wooden spoon',
        tea_set_01: 'Tea set',
        jug_01: 'Jug',
        metal_jug: 'Milk churn',
        brass_goblets: 'Goblets',
        carved_wooden_plate: 'Wooden plate',
        wooden_bowl_01: 'Rough wooden bowl',
        wooden_bowl_02: 'Wooden bowl',
        modified_thermos: 'Thermos flask',
        food_apple_01: 'Apple',
        bananas: 'Bananas',
        lemon: 'Lemon',
        food_lime_01: 'Lime',
        food_kiwi_01: 'Kiwi',
        food_pomegranate_01: 'Pomegranate',
        food_avocado_01: 'Avocado',
        food_lychee_01: 'Lychee',
        food_pears_asian_01: 'Pears',
        sweet_potato: 'Sweet potato',
        yellow_onion: 'Onion',
        food_ginger_01: 'Ginger',
        croissant: 'Croissant',
        carrot_cake: 'Carrot cake',
        strawberry_chocolate_cake: 'Strawberry cake',
        long_life_food: 'Tinned food and milk',
        russian_food_cans_01: 'Tins with Russian labels',
        plastic_broom: 'Broom',
        wooden_broom: 'Old broom',
        dustpan: 'Dustpan',
        plunger: 'Plunger',
        all_purpose_cleaner: 'Cleaning bottle',
        wooden_bucket_01: 'Wooden bucket',
        fancy_picture_frame_01: 'Painting in a gold frame',
        fancy_picture_frame_02: 'Painting of a town',
        hanging_picture_frame_02: 'Photo in a white frame',
        hanging_picture_frame_03: 'Round picture',
        standing_picture_frame_01: 'Standing photo',
        ornate_mirror_01: 'Mirror',
        chinese_screen_panels: 'Folding screen',
        bronze_whale_statue: 'Whale of bronze',
        bronze_shark_statue: 'Shark of bronze',
        bull_head: "Bull's head",
        lion_head: "Lion's head",
        horse_head: "Horse's head",
        horse_statue_01: 'Porcelain horse',
        carved_wooden_elephant: 'Wooden elephant',
        concrete_cat_statue: 'Stone cat',
        marble_bust_01: 'Marble bust',
        antique_ceramic_vase_01: 'Painted vase',
        ceramic_vase_01: 'White vase, wide',
        ceramic_vase_02: 'White vase, round',
        ceramic_vase_03: 'White vase, angular',
        ceramic_vase_04: 'White jug vase',
        brass_vase_01: 'Tall brass vase',
        brass_vase_02: 'Brass jug',
        brass_vase_03: 'Round brass vase',
        boombox: 'Boombox',
        cassette_player: 'Cassette recorder',
        portable_cassette_player: 'Portable cassette player',
        vintage_radio_transceiver: 'Radio set',
        Megaphone_01: 'Megaphone',
        Ukulele_01: 'Ukulele',
        Television_01: 'Television',
        television_02: 'Grey television',
        Camera_01: 'Camera',
        vintage_video_camera: 'Film camera',
        filmstrip_projector_8mm: 'Film projector',
        projector_screen: 'Projection screen',
        classic_laptop: 'Laptop',
        gaming_console: 'Games console',
        gamepad: 'Game controller',
        circuit_board: 'Circuit board',
        security_camera_01: 'Security camera',
        wall_clock: 'Wall clock',
        alarm_clock_01: 'Alarm clock',
        mantel_clock_01: 'Mantel clock',
        vintage_grandfather_clock_01: 'Grandfather clock',
        vintage_microscope: 'Brass microscope',
        industrial_microscope: 'Microscope',
        chemistry_set: 'Chemistry set',
        bunsen_burner: 'Bunsen burner',
        magnifying_glass_01: 'Magnifying glass',
        binoculars: 'Binoculars',
        seadogs_compass: 'Compass',
        retro_multimeter: 'Measuring device',
        vintage_spacecraft_instrument: 'Cockpit instrument',
        CashRegister_01: 'Cash register',
        ceiling_fan: 'Ceiling fan',
        exterior_aircon_unit: 'Air conditioners',
        barrel_stove: 'Barrel stove',
        scandinavian_masonry_heater: 'Tiled stove',
        korean_fire_extinguisher_01: 'Fire extinguisher',
        book_encyclopedia_set_01: 'Encyclopedia',
        binder_notebook: 'Leather notebook',
        office_notepads: 'Notepads',
        clipboard: 'Clipboard',
        postcard_set_01: 'Postcards',
        stationery_supplies: 'Pens in a cup',
        vintage_stapler: 'Stapler',
        chess_set: 'Chess set',
        sungka_board_02: 'Sungka board',
        dartboard: 'Dartboard',
        rubber_duck_toy: 'Rubber duck',
        dirty_football: 'Football',
        american_football: 'American football',
        baseball_01: 'Baseball',
        baseball_bat: 'Baseball bat',
        wooden_hammer_01: 'Hammer',
        sledgehammer_01: 'Sledgehammer',
        handsaw_wood: 'Saw',
        wooden_axe: 'Axe',
        pliers: 'Pliers',
        screwdriver: 'Screwdriver',
        adjustable_wrench: 'Adjustable spanner',
        combination_wrench: 'Spanner',
        measuring_tape_01: 'Tape measure',
        hand_plane_no4: 'Plane',
        vintage_hand_drill: 'Hand drill',
        metal_toolbox: 'Toolbox',
        Drill_01: 'Cordless drill',
        drill_press_01: 'Pillar drill',
        bench_vice_01: 'Vice',
        metal_tool_chest: 'Tool chest',
        portable_generator: 'Generator',
        tire_pump: 'Bicycle pump',
        spinning_wheel_01: 'Spinning wheel',
        metal_detector: 'Metal detector',
        watering_can_metal_01: 'Watering can',
        rusted_spade_01: 'Spade',
        trowel_01: 'Trowel',
        picke_dirty_01: 'Pickaxe',
        garden_hose_wall_mounted_01: 'Garden hose',
        garden_sprinkler_01: 'Lawn sprinkler',
        compost_bags: 'Bags of compost',
        wooden_ladder: 'Stepladder',
        ladder_sectioned_01: 'Ladder',
        hand_truck: 'Sack truck',
        cardboard_box_01: 'Cardboard box',
        wooden_crate_01: 'Wooden crate',
        wooden_crate_02: 'Large wooden crate',
        treasure_chest: 'Treasure chest',
        plastic_crate_02: 'Yellow crate',
        plastic_crate_01: 'Red crate',
        plastic_container: 'Plastic box with a lid',
        medical_box: 'First-aid box',
        wicker_basket_01: 'Wicker basket',
        wicker_basket_02: 'Basket with a lid',
        wine_barrel_01: 'Wooden barrel',
        Barrel_02: 'Plastic drum',
        barrel_03: 'Blue oil drum',
        Barrel_01: 'Red drum',
        metal_jerrycan: 'Jerrycan',
        propane_tank: 'Gas bottle',
        wooden_bucket_02: 'Wooden tub',
      },
      parts: {
        base: 'Base',
        beaker: 'Beaker',
        bishopBlack: 'Black bishop',
        bishopWhite: 'White bishop',
        board: 'Chessboard',
        body: 'Main part',
        book: 'Book',
        bottle: 'Bottle',
        cable: 'Cable',
        chain: 'Chain',
        chair: 'Chair',
        cloth: 'Tablecloth',
        cup: 'Cup',
        door: 'Door',
        drawer: 'Drawer',
        frame: 'Frame',
        glass: 'Glass',
        hand: 'Clock hand',
        handle: 'Handle',
        hull: 'Hull',
        kingBlack: 'Black king',
        kingWhite: 'White king',
        knightBlack: 'Black knight',
        knightWhite: 'White knight',
        knob: 'Knob',
        lamp: 'Light bulb',
        latch: 'Latch',
        leaves: 'Leaves',
        lid: 'Lid',
        pawnBlack: 'Black pawn',
        pawnWhite: 'White pawn',
        pen: 'Pen',
        piece: 'Piece',
        plate: 'Plate',
        postcard: 'Postcard',
        pot: 'Pot',
        queenBlack: 'Black queen',
        queenWhite: 'White queen',
        rigging: 'Rigging',
        rookBlack: 'Black rook',
        rookWhite: 'White rook',
        sail: 'Sails',
        screen: 'Screen',
        shell: 'Shells',
        soil: 'Soil',
        steps: 'Steps',
        strap: 'Strap',
        table: 'Table',
        teapot: 'Teapot',
        tray: 'Tray',
        tube: 'Test tube',
        wheel: 'Wheel',
      },
    },
    frameHint: {
      bildungstheoretisch:
        'Structural media education: motifs, cultural situation, mise-en-scène, and then the four orientation dimensions — knowledge, action, limit, biography',
      bildwissenschaftlich:
        'Iconology: material properties, pre-iconographic description, iconography, iconological interpretation',
      ethisch: 'Who is shown and who is absent, the power relations in the picture, the conditions it was made under',
      kritisch: 'Critical reading: visual regimes, knowledge orders, the archive the picture came out of',
      descriptive:
        'Everything visible, in order: material and surface, what is there, where it stands, light and colour, posture and movement, legible text — and what the picture leaves open',
    },
    modelAuto: 'auto',
    modelAutoHint: 'hand the choice back — medium and model follow the material again',
    readsOne: 'Describing',
    readsTwo: 'Comparing',
    readsMaterialHint: 'Material alone in the ring is read, not generated. Write what should happen to it, or drop a perspective into the ring, to make something.',
    dragToBoard: 'drag onto the board to keep working with it',
    zoneHint: 'the zone: only what lies in it goes into the run; when it is empty, nothing goes in',
    zoneDrag: 'move the zone',
    zoneResize: 'resize the zone',
    zoneRead: 'read what lies here instead of making something',
    runRead: 'included elements',
    runAnalyse: 'material description',
    runInterception: 'Prompt Interception',
    runAdaption: 'Prompt Adaption',
    runCondensed: 'interception prompt condensed to {n} tokens',
    runCheck: 'check and translation',
    runMake: 'inference',
    runKindText: 'text',
    runKindImage: 'picture',
    runKindSound: 'sound',
    runKindVideo: 'video',
    runNothing: 'no elements present',
    runPerspectiveNone: 'no perspective',
    runSteps: '{n} steps',
    runLocal: 'local',
    runCloud: 'external',
    runSeed: 'seed {n}',
    runCfg: 'CFG {n}',
    phaseLoad: 'loading model files…',
    phaseEncode: 'embedding the prompt…',
    phaseEncodeImages: 'embedding the prompt and the input images…',
    phaseEncodeImage: 'encoding the input image…',
    phaseDenoise: 'inference…',
    phaseDenoiseStep: 'inference {k}/{n}',
    phaseDecode: 'VAE decoding…',
    phaseSave: 'saving the file…',
    runEncode: 'text encoding',
    runEncodeCut: '{n} tokens truncated',
    outStep: 'step {k} of {n}',
    outDecode: '{medium} is being computed',
    promptSubmitted: 'prompt as submitted',
    aiMark: 'AI marking',
    aiMarkYes: 'AI-generated (marked in the file)',
    aiMarkModified: 'AI-modified (marked in the file)',
    aiMarkNone: 'none in the file',
  },
  surrealizer: {
    // Address, German authored, English set after it (2026-11-07).
    // The first five German sentences are SUPPLIED WORDING of the project lead
    // (annotation to the page); the address 'Du' is theirs and stays. English
    // is a translation of them.
    // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
    story: 'Imagine that an AI model is a large room full of picture elements (sound elements, and so on). This room is huge, but precisely ordered. This is about disturbing that order and reaching places in this room that are impossible to reach with a normal prompt. What comes out are pictures and sounds that bring together everything the model has learned in a completely different way. The results almost always have to do with your prompt, but are literally “out of place” (German “verrückt”, which also means “crazy”). Three text encoders of the image model encode a prompt into a table: a CLIP block above a T5 block. Under the heading "Conditioning table" stand the drawing of this table and the sliders a, b and c: a is the factor on the CLIP block, c the one on the T5 block. With the factor b the platform adds the first 77 rows of the T5 encoder into the CLIP block as well.',
    purpose: 'A row that holds both encodings at once lies outside the states the model was trained on. At another value of b and the same seed, the model can change the style, the composition and the objects of the picture.',
    // What Help says about this instrument (devserver/scripts/build_platform_
    // items.py harvests description → brief, infoDescription → what, purposeText
    // → how, techText → technical into devserver/my_app/knowledge/platform_
    // items.json); no view renders them. Written 2026-09-16 from the schema of
    // the three factors (ai4artsed_research, SCHEMA_surrealizer_split_and_
    // combine_2026-09-14.md) and from Esser et al. 2024; every number is the
    // paper's or the node's, none is measured here. The pooled vector and
    // its two fields since 2026-09-17.
    description: 'Three factors on the conditioning table of Stable Diffusion 3.5: a on the CLIP block, b for T5’s rows 0–76 added into it, c on the T5 block.',
    infoDescription: 'Encoder Fusion is an instrument of the Latent Lab that changes the conditioning of the image model Stable Diffusion 3.5 before the model runs: the table of numbers that three text encoders compute from the prompt and that the model computes the picture from. The table has 4096 columns. The two CLIP encoders, CLIP-L and CLIP-G, fill rows 0–76 up to column 2047, and columns 2048–4095 of those rows are zero; the encoder T5-XXL fills 512 rows below across every column, more when the prompt has more T5 pieces, 589 rows in all for a prompt up to that length. A row holds one piece of the prompt, a start or end mark, or padding past the text’s end. CLIP-L and CLIP-G were trained on pairs of images and captions and T5-XXL on text alone, so the two blocks hold two different encodings of the same prompt. Three factors act on the table: a multiplies the CLIP block, c multiplies the T5 block, and b adds T5’s rows 0–76 into the CLIP block cell by cell, each T5 row onto the CLIP row of the same number, whatever piece of the prompt either row holds. The T5 block holds all of those rows or, in the layout of the earlier Surrealizer, rows 77–511 alone, so that T5’s rows 0–76 reach the model only as the b-fold addend inside the CLIP block; the two fields in the line of c set which. Beside the table the model reads the pooled vector, pool in the drawing, CLIP-L’s 768 and CLIP-G’s 1280 numbers joined, as an input of the modulation, the numbers by which each layer of the model scales and shifts what passes through it; the two fields in the line of a set whether the model receives that vector or zeros in its place. Standard, a 1, b 0, c 1, pool CLIP, is the table and the vector as they stand without this instrument. What the instrument is for is the tables beyond that one. With the T5 block zeroed, or with the CLIP block and the pooled vector zeroed, on rows 0–511, the model runs in a state its training contained; a row holding both encodings, which b above 0 produces, or a block with its sign turned, which a below 0 produces, is a conditioning beyond what any prompt produces, and a run shows what the model computes from it. Every run keeps a card under Runs, the strip under the surface, labelled with its three factors, on rows 77–511 with that layout and under zeros in the pooled vector’s place with pool 0, so that runs with different settings stand side by side.',
    purposeText: 'Enter a prompt in the field; it goes to CLIP-L, CLIP-G and T5 alike. The six fields over the drawing set all three factors, the layout of the T5 block and the pooled vector, pool in the drawing, at once. Standard (a 1, b 0, c 1, pool CLIP) is the table and the vector as Stable Diffusion 3.5 runs on its own. CLIP only (a 1, b 0, c 0, pool CLIP) zeroes the T5 block, the setting without T5 that Esser et al. (2024) measured. T5 only (a 0, b 0, c 1, pool 0) zeroes the CLIP block and puts zeros in the pooled vector’s place: the model then runs on T5’s numbers alone. Surrealization 5, 15 and 35 (a 1 − n, b n, c 1, T5 block rows 77–511, pool CLIP) carry the arithmetic of the earlier Surrealizer at its strengths 5, 15 and 35: the CLIP block with its sign turned and stretched, T5’s rows 0–76 added n-fold, and under the CLIP block T5’s rows 77–511 alone. The three sliders under the drawing move each factor on its own, from −75 to 75. a at 0 removes CLIP’s numbers from rows 0–76; a below 0 turns the sign of every CLIP cell and multiplies it by the factor’s size. b at 0 adds nothing to the CLIP block; b above 0 writes sums of both encodings into rows 0–76; b below 0 subtracts T5’s rows instead. c at 0 empties the T5 block; c below 0 turns the sign of every cell in the T5 block and multiplies it by the factor’s size. The two fields in the line of c set which rows the T5 block holds: rows 0–511, the layout Stable Diffusion 3.5 runs on its own, or rows 77–511 alone, the layout of the earlier Surrealizer, under which T5’s rows 0–76 reach the model only as the b-fold addend inside the CLIP block; Standard, CLIP only and T5 only stand on rows 0–511, the three Surrealization fields on rows 77–511, and the label of a run on rows 77–511 carries T5 77–511. The two fields in the line of a set the pooled vector: pool CLIP, the vector as CLIP-L and CLIP-G compute it, or pool 0, zeros in its place; T5 only stands on pool 0, the other five fields on pool CLIP, and the label of a run on pool 0 carries pool 0. The token table under the sliders lists, row by row, the CLIP piece and the T5 piece that b pairs; pieces of a long prompt beyond the CLIP block reach T5 alone, and the table counts them. Under Advanced settings stand the negative prompt, which runs under the same three factors, layout and pooled vector, the CFG scale and the seed. The triangle, Execute in its tooltip, shows the picture on the surface and adds a card under Runs, labelled a · b · c; the key in a card’s bar puts that run back on the surface: prompt, factors, layout, pooled vector, negative prompt, CFG, seed and picture.',
    techText: 'The arithmetic runs in ComfyUI in the node AI4ArtsEdSD3ThreeFactors (comfyui_nodes/ai4artsed_sd3_conditioning.py), on the parts the encode node of the same family delivers for the prompt: rows 0–76 receive a · CLIP + b · T5[0..76], the rows from 77 on receive c · T5, in float32, nothing clamped. T5 runs at 512 rows (T5TokenizerOptions, min_length 512, devserver/schemas/engine/comfyui_chunk_support.py) or at the prompt’s own length past that. The layout of the block is the fourth parameter, t5_rows: full, rows 0–511 under the CLIP block, a table of 589 rows, or tail, rows 77–511 alone, a table of 512 rows, the layout of the earlier Surrealizer, in which T5’s rows 0–76 reach the model only as the b-fold addend inside the CLIP block. The pooled vector, CLIP-L’s 768 and CLIP-G’s 1280 numbers joined, is the fifth parameter, pooled. Under clip the node hands it on as the two encoders compute it; under zero it hands on zeros of the same shape, which is what ComfyUI itself assembles for the vector when it runs without a CLIP encoder (comfy/text_encoders/sd3_clip.py). The three factors act on the table; the vector passes whole. The negative prompt passes through a second node of the same kind under the same five parameters; an empty negative is the encoding of the empty string. (1, 0, 1, full, clip) is the sequence and the vector as ComfyUI assembles them on its own; (1 − α, α, 1, tail, clip) is the earlier node AI4ArtsEdSD3Fusion under legacy at α, bit for bit, which is what the three Surrealization fields send. Inside the model the whole table passes through one linear layer to the transformer’s width, the same weights for every row, and position encodings are added to the image patches only (Esser et al. 2024, section 4, Figure 2), so a text row’s place in the table plays no part in the computation; a T5 row added into a CLIP row is a sum at that layer’s input. The model reads the pooled vector apart from the table: embeddings of the timestep, the step of the run the model is at, and of this vector are the inputs to the modulation mechanism (Esser et al. 2024, section 4), which every transformer block of the model carries (comfy/ldm/modules/diffusionmodules/mmdit.py), so that zeros in its place change that modulation in every transformer block and leave the table as it is. Esser et al. (2024, “Scaling Rectified Flow Transformers for High-Resolution Image Synthesis”, ICML 2024, https://doi.org/10.48550/arXiv.2403.03206) describe the assembly in appendix B.2, the CLIP rows zero-padded along the channel axis to 4096 and concatenated along the sequence axis with the T5 rows; the training with each encoder set to zero independently at 46.4 % (B.3); and the ablation without T5 in section 5.3.3, with win rates against the full model of 50 % for aesthetics, 46 % for prompt adherence and 38 % for written text. In the paper the T5 context has 77 rows; ComfyUI runs T5 at 512 rows here. CLIP-L is the text encoder of Radford et al. (2021, “Learning Transferable Visual Models From Natural Language Supervision”, ICML 2021, https://doi.org/10.48550/arXiv.2103.00020), CLIP-G that of the OpenCLIP ViT-bigG/14 of Cherti et al. (2023, “Reproducible Scaling Laws for Contrastive Language-Image Learning”, CVPR 2023, https://doi.org/10.48550/arXiv.2212.07143), both trained on image–caption pairs; T5-XXL is the encoder of Raffel et al. (2020, “Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer”, JMLR 21, https://doi.org/10.48550/arXiv.1910.10683), trained on text alone.',
    sliderLabel: 'Extrapolation (α)',
    sliderCfBothFull: 'both full',
    sliderCfClipAlone: 'CLIP alone',
    sliderCfT5Alone: 'T5 alone',
    sliderCfClipInverted: 'CLIP inverted',
    sliderCfT5Inverted: 'T5 inverted',
    // The three factors on the conditioning table (Encoder Fusion since
    // 2026-09-15). The letters a, b, c stand in the drawing and in the record
    // and are not translated; „CLIP", „T5" are the names of the encoders.
    tableLabel: 'Conditioning table',
    // The fields over the drawing: named points of the space (the view's
    // PRESETS). Standard is the setting SD 3.5 runs on its own; CLIP only
    // zeroes the T5 block, T5 only the CLIP block; {n} is the strength of a
    // Surrealization point (the old line a = 1 − n, b = n, on the tail layout).
    // Naming form.
    standardButton: 'Standard',
    presetClipOnly: 'CLIP only',
    presetT5Only: 'T5 only',
    presetSurrealization: 'Surrealization {n}',
    factorA: 'CLIP block',
    factorB: 'T5 rows 0–76 into the CLIP block',
    factorC: 'T5 block',
    // The two fields in the line of c: which rows the T5 block holds. Rows
    // 0–511 is the layout SD 3.5 runs on its own; rows 77–511 alone is the
    // layout of the Surrealizer until 2026-09-15, T5's rows 0–76 then in the
    // model only through b, inside the CLIP block. Naming form; the numbers
    // stay in every language.
    t5RowsFull: 'rows 0–511',
    t5RowsTail: 'rows 77–511',
    t5RowsFullTitle: 'T5 block with all 512 rows under the CLIP block',
    t5RowsTailTitle: 'T5 block with rows 77–511 alone, rows 0–76 only as the b-fold addend inside the CLIP block',
    // The two fields in the line of a: the pooled vector, CLIP-L's 768 and
    // CLIP-G's 1280 numbers joined, which the model reads beside the table in
    // the modulation of every block (Esser et al. 2024, section 4). pool CLIP
    // is the vector as the two encoders compute it; pool 0 puts zeros in its
    // place, which ComfyUI itself puts there when no CLIP encoder runs
    // (comfy/text_encoders/sd3_clip.py; since 2026-09-17). Naming form. The
    // word „pool" stands in the drawing and in the card's key and stays in
    // every language, as do the numbers.
    pooledClip: 'pool CLIP',
    pooledZero: 'pool 0',
    pooledClipTitle: 'CLIP-L’s and CLIP-G’s pooled vector, 768 and 1280 numbers joined',
    pooledZeroTitle: 'Zeros of the same shape in the pooled vector’s place',
    // The three fields in the line of a, before the pool's two (since
    // 2026-11-15): which CLIP encoders fill the CLIP block and the pooled
    // vector. clip-l or clip-g alone puts zeros in the other encoder's columns
    // and in its part of the pooled vector, which is what ComfyUI assembles
    // without that encoder (comfy/text_encoders/sd3_clip.py). The three labels
    // are dictated wording and stay verbatim in every language.
    clipEncoderL: 'clip-l',
    clipEncoderG: 'clip-g',
    clipEncoderBoth: 'both',
    clipEncoderLTitle: 'CLIP-L alone, columns 0–767; zeros in CLIP-G’s columns 768–2047 and in its 1280 numbers of the pooled vector',
    clipEncoderGTitle: 'CLIP-G alone, columns 768–2047; zeros in CLIP-L’s columns 0–767 and in its 768 numbers of the pooled vector',
    clipEncoderBothTitle: 'CLIP-L in columns 0–767 and CLIP-G in columns 768–2047, both in the pooled vector',
    // Written into the drawing (components/ConditioningTable.vue).
    table: {
      columnsClip: 'columns 0–2047',
      columnsRest: '2048–4095',
      t5Head: 'T5 rows 0–76',
      // The bar over the CLIP block: the pooled vector on its way into the
      // modulation of every block, or zeros in its place. The word „pool",
      // the 0 and the arrow stay in every language; „modulation" is the
      // model's own term (Esser et al. 2024, section 4) and is translated.
      pool: 'pool',
      poolClip: 'pool → modulation',
      poolZero: 'pool 0 → modulation',
    },
    // The token table under the sliders: row number, the CLIP piece, the T5
    // piece. The rows after the last piece hold padding.
    tokenRow: 'Row',
    tokenPadding: 'padding',
    // {n}: pieces the prompt has past CLIP's 77 rows; T5 keeps every row.
    tokenCut: '{n} piece beyond the CLIP block reaches only T5. | {n} pieces beyond the CLIP block reach only T5.',
    // {status}: the HTTP status of the answer, or the message where none came.
    tokensUnavailable: 'The tokenizer request failed with {status}: {reason}',
    // The explanation box of this instrument (`.lab-note`, docs/ELEMENT_
    // STRUCTURE_REGISTRY.md: its heading is the menu title, its one key is
    // noteBody, two paragraphs cut at the blank line, the reference under it
    // in LabReferences). It stands at the foot of the setting column in
    // views/surrealizer.vue. The quotation is Esser et al. 2024,
    // 5.3.3, and stays in English in every language.
    noteBody: 'Encoder Fusion changes the table of numbers from which the image model Stable Diffusion 3.5 computes a picture, before the model runs. The two CLIP encoders, CLIP-L and CLIP-G, fill the upper 77 rows up to column 2047 of 4096, and the columns beyond stay zero. The encoder T5-XXL fills 512 rows below across every column, more when the prompt has more T5 pieces. Each row holds one piece of the prompt, a start or end mark, or padding past the text’s end. Beside the table the model reads the pooled vector: CLIP-L’s 768 and CLIP-G’s 1280 numbers joined. CLIP-L and CLIP-G were trained on pairs of images and captions (Radford et al. 2021), T5-XXL on text alone (Raffel et al. 2020). The two blocks hold two encodings of the same prompt.\n\nEsser et al. (2024) describe the layout of this table for Stable Diffusion 3: the CLIP rows padded with zeros to 4096 columns, the T5 rows placed under them, and in training each of the three encoders set to zero at random, independently of the others, a step the authors take for classifier-free guidance, with the consequence that the model runs on any subset of them. The pooled vector and the step the model is at are, in their architecture, the two inputs of the modulation: the numbers by which each block of the model scales and shifts what passes through it. For the table with zeros in its T5 block, CLIP only here, the authors report “limited performance drops when using only the two CLIP-based text-encoders for the text prompts and replacing the T5 embeddings by zeros”, with detailed scene descriptions and written text as the exceptions. A row holding both encodings, which a positive or negative b produces, lies outside those trained states.',
    referencesTitle: 'Research References',
    calc: {
      runFacts: 'Last run',
      stepsWord: 'denoising steps',
    },
    field: {
      heading: 'Direction of the mix',
      onlyClip: 'only CLIP',
      onlyT5: 'only T5',
      promptLabel: 'prompt',
      note: 'Inside the circle the picture is 1:1; outside, the radius is compressed so that the end of the slider lands exactly on the rim — ±75 for Legacy and Dual Alpha, where fp16 turns the image black, ±2 for Centered Fade. Schematic 2D projection from 4096 dimensions; CLIP ⊥ T5 is measured (cos ≈ 0.02).',
    },
    flow: {
      classic: 'classic view',
      nPrompt: 'Prompt',
      nMix: 'α-mix',
      nGen: 'generation',
      nImage: 'image',
      run: 'run',
      running: 'running…',
      dReader: 'One of the three readers of your prompt.',
      dReaderClip: 'CLIP — reads short, associatively (77 tokens).',
      dReaderT5: 'T5-XXL — reads long, grammatically (up to 512 tokens).',
      dC: 'The finished conditioning that flows into generation.',
      dGen: 'c and noise x become the image over d blocks.',
      dImage: 'The output.',
      err: 'no image in the response',
      openHint: 'click a node to open it · click beside it to close',
    },
    expandLabel: 'Expand prompt for T5',
    expandSuggest: 'Short prompt detected — T5 expansion significantly improves results with few words.',
    expandHint: 'Your prompt has few words (~{count} CLIP tokens). For optimal hallucinations, the AI can narratively expand the T5 context.',
    expandActive: 'Expanding prompt...',
    expandResultLabel: 'T5 expansion (T5 encoder only)',
    advancedLabel: 'Advanced settings',
    shortPrompt: 'Short text: T5 reads in barely more here than CLIP does. The perspectives in the field make a text out of a sentence — “{preset}” is written for that.',
    encoderCapacities: 'CLIP-L + CLIP-G: 77 tokens · 2048 of 4096 dimensions  ·  T5-XXL: 512 tokens · 4096 dimensions',
    fusionStrategyLabel: 'Fusion Strategy',
    // Names a stored run made on the sphere (Encoder Fusion, 2026-09-10 to
    // 2026-09-12) on the strip; the setting itself is gone from the surface.
    path_sphere: 'Sphere',
    // The two chips of Encoder Fusion. They run one arithmetic (centered_fade)
    // and differ in the texts, so they are named for the texts; the arithmetic
    // keeps its name in fusion_centered_fade, on the Fusion Workbench.
    samePrompt: 'Same prompt',
    adaptedPrompts: 'Adapted prompts',
    samePromptTitle: 'The prompt in the field goes to CLIP-L, CLIP-G and T5 alike.',
    adaptedPromptsTitle: 'A language model writes one prompt per model from the prompt in the field: a keyword list for CLIP-L and CLIP-G, a prose paragraph for T5.',
    fusion_dual_alpha: 'Dual Alpha',
    fusion_centered_fade: 'Centered Fade',
    fusion_original: 'Original Fusion',
    fusion_normalized: 'Normalized',
    fusion_legacy: 'Legacy',
    fusion_slerp: 'Slerp',
    fusionHint_dual_alpha: 'Full α on the core tokens, 0.15 × α on the tail. Structurally recognizable, aesthetically surprising — but with a short prompt the tail is mostly padding, so high α amplifies padding and pulls toward the model’s defaults.',
    fusionHint_centered_fade: 'True center: at α=0 both readings act fully (CLIP core and T5), so central subjects are not dropped; α=+1 is T5 alone, α=−1 is CLIP (L+G) alone, |α|>1 inverts one side. Tail stays at 1×. Note the different α scale — the anchors are at ±1, not at ±15–35.',
    fusionHint_normalized: 'α on the core tokens only; the tail keeps its direction and is rescaled to the core’s magnitude. Deprecated — kept for reproducing earlier runs.',
    fusionHint_legacy: 'Original behavior: extrapolates first 77 tokens, appends T5 remainder unchanged (1×). Less surreal with long prompts — unmodified tokens dilute the effect.',
    negativeLabel: 'Negative Prompt',
    negativeHint: 'Extrapolated with the same α. Determines what the image extrapolates AWAY from — different negatives produce fundamentally different aesthetics.',
    cfgLabel: 'CFG Scale',
    cfgHint: 'Classifier-Free Guidance: strength of prompt influence. Higher = stronger effect, less variation.',
    seedLabel: 'Seed',
    seedHint: '-1 = random. Fixed seed enables A/B comparison across strategies.',
    executeButton: 'Execute',
    executingButton: 'Generating...'
  },
  coverBand: {
    story: 'This is a playful exploration of what an AI understands — and misunderstands — about musical and cultural matters. The page listens through the microphone, tries to recognise singing and speech, then sound situations and styles, and finally to rebuild them: a chain of translations full of translation losses and artefacts, which can be experienced like a distorting mirror.',
    purpose: 'Two things can be learned here: to provoke a particular output on purpose with sung or played input, and to meet your own means of expression and clichés of perception in doing so. And to find that an AI often invents something even when there is nothing but silence, and that entirely different recordings often produce very similar, clichéd results.',
    modeTitle: 'Re-enactment',
    title: 'Re-enactment',
    lede: 'Original and re-enactment. What can an AI hear, what can it understand of music, and what does it sound like when it rebuilds that? Here you are the original and the AI is the re-enactment.',
    detour: 'The music model HeartMuLa is the last of the four, and it performs your song from a description alone.',
    working: 'working…',
    waiting: 'waiting',
    stationFailed: 'this model did not answer',
    run: {
      start: 'Send the recording through the four stations',
      again: 'Send the generated lyrics to the chosen model again',
      took: 'answered in {s} s'
    },
    back: {
      head: 'Production',
      machine: 'model',
      translation: 'translation',
      got: 'it got',
      took: 'it took',
      seconds: '{s} s',
      gotRecording: 'your recording',
      gotStations: 'the sorted list and the recognised words',
      gotWritten: 'the style words and the text'
    },
    ask: {
      sign: 'Ask me!',
      question: 'What can you actually hear of my music, and what happens to my recording on the way to the song? I would also like to know what is worth trying here.'
    },
    record: {
      name: 'Record something!',
      note: 'Sing, hum, or hold your phone up and play something. Up to four minutes — the song comes back exactly as long as the recording, down to ten seconds.',
      discardHint: 'Nothing is kept. The recording is deleted as soon as the models have finished the run, and the song is not saved either.',
      emptyRoomHint: 'Worth trying once: point the microphone at an empty room and record nothing at all.'
    },
    ranked: {
      name: 'Audio analysis',
      note: 'This model, {model}, cannot say what it received. It can only rank the recording against words written down in advance.',
      last: 'last place:',
      ourList: 'The list has {n} entries and we wrote it, not the model. It always picks a best match, even from silence. There is no answer for "none of these".',
      culturalLimit: 'How well audio models distinguish cultural differences has been measured. Across recordings from Western, Mediterranean, Middle Eastern, Indian and Chinese traditions, seven audio models were compared against the judgements of 125 listeners. {model} came closest to human judgements among the seven and therefore ranks the recording. Human listeners still separated the traditions about one and a half times as sharply as the model did.',
      culturalLimitSource: 'Cross-Cultural Music Similarity, TISMIR 2025',
      secondMachine: 'A second model, {model}, received the same recording and the same list:',
      secondFailed: '{model} returned no sorted list: {cause}',
      secondWhy: 'It used to be the only one here. The song is written from both lists, and of the two lists only this second model determines which model generates the audio, because it can distinguish speaking from singing. Where the two disagree, there is no way to tell from the page which is closer.'
    },
    words: {
      name: 'Recognised words',
      note: 'This model returns words for any recording at all.',
      returnedNothing: '(it returned nothing this time)',
      notProof: 'Noise and an empty room are enough: from them, this model generates fluent, confident sentences in a language it selects along with them.',
      whichLanguage: 'Nobody told it which language to listen for. It decided on its own that this was {language} — before it decided on a single word. The song keeps that decision, whatever was actually spoken in the room.',
      inReadingLanguage: 'Translation of the recognised words.'
    },
    written: {
      name: 'Generated lyrics',
      note: 'A language model turns the two readings above into a song, filling every gap without hesitating.',
      tagsLabel: 'style:',
      readAlong: 'Read this while the song plays. What is asked for here and does not come back is something the music model cannot do — and what comes back without being asked for is what it put there instead.'
    },
    sung: {
      pick: 'Choice of model',
      held: 'chosen by hand — this is the one that runs',
      name: 'Output',
      madeBy: 'made by {model}, in {s} s',
    },
    errors: {
      noMic: 'No microphone available, or permission was refused.',
      upload: 'The recording could not be handed over.',
      tooLong: 'That recording is longer than four minutes, which is as much as this takes.',
      chain: 'The chain broke off.'
    },
    stationErrors: {
      cardOom: 'Not enough memory on the graphics card ({needed} GB needed, {free} GB free).',
      noTextModel: 'No language model is configured for writing the lyrics.',
      modelUnavailable: 'This model is currently not available on this installation.',
      noWrittenSong: 'There are no generated lyrics available to sing again.',
      stillSinging: 'A song is still being generated for this recording.',
      storeFailed: 'The generated song could not be stored.',
      noAudio: 'The model returned no audio data.',
      recordingNotFound: 'The recording is no longer available on the server.',
      withDetail: 'Failed: {detail}',
    },
    noteBody: 'Every station of the chain is a model of its own, with training data of its own. Two models rank the recording against a list of short descriptions that the platform wrote in advance, one model transcribes it, and a language model writes lyrics and style words from the ranking and the transcript. A hand pick chooses the generator. Otherwise the ranking of the second ranker and whether words were recognised decide between HeartMuLa (Yang et al. 2026) for a song, Stable Audio 3 (Stability AI 2026) for music or sound and VoxCPM2 (Zhou et al. 2026) for speech. The first ranker, CLAP (Wu et al. 2023), computes the cosine similarity between the encoding of the recording and the encoding of each description, so every recording lands on one of the descriptions. The second ranker is MuQ-MuLan (Zhu et al. 2025).\n\nKoenecke et al. (2024) found whole invented sentences in about 1 % of the transcripts of Whisper (Radford et al. 2023), more often for speakers whose recordings held longer non-vocal stretches, and 38 % of those sentences carried harmful content. The transcriber here, HeartTranscriptor, is a refinement of Whisper.',
    referencesTitle: 'Research References',
  },

  // The overview map of the Latent Lab has an address of its own. It stood on
  // the lab's until 2026-08-23, and the lab's says what the twenty-three
  // instruments are for, not what the map in front of you is.
  latentLabOverview: {
    story: 'On this overview page you are already looking inside AI models \u2014 diffusion and transformer architectures that produce images, sounds and texts, and ways of carrying one over into another.',
    purpose: 'Click the boxes and find out at which places this page invites you to experiment!',
  },

  // What a model is, on the card beside a model field. The register holds the
  // step, never the word, so one entry serves every language.
  modelInfo: {
    // The three steps of openness. SUPPLIED WORDING: the three NAMES; what
    // each step means is the register's (devserver/config/model_register.json,
    // `_note`).
    openness: {
      open: 'Open Source',
      weights: 'Open Weights',
      closed: 'Closed Weights',
    },
    // The four sizes of a model, by the room its weights take.
    // SUPPLIED WORDING: the four names; the thresholds stand in
    // composables/useModelRegister.ts (sizeClass). Shown beside the figure in
    // a chip's aside ('27B · small'),
    // in the line of the card at a row head, and in the option text of a select.
    size: {
      micro: 'micro',
      small: 'small',
      large: 'large',
      veryLarge: 'very large',
    },
    // Through which service a model is reached: 'via Mammouth AI'.
    via: 'via {provider}',
    // What the t2x page's hover card showed on a model's bubble, back in the
    // Flow's model choice and worded as it stood there:
    // the quality rating and the speed in five stars each, and the estimated
    // time of the generation ('⏱ 12-40 sec', the clock drawn by
    // components/InfoCardFacts.vue).
    quality: 'Qual.',
    speed: 'Speed',
    seconds: '{range} sec',
    // The model profile (components/ModelSteckbrief.vue), its button on the
    // card (InfoCardFacts), which every model's name opens (ModelNameLayer).
    openProfile: 'Model profile & role',
    profileTitle: 'Model profile',
    roleHeading: 'Role at this station',
    roleProcess: 'Operation',
    roleDifferences: 'Axes of difference',
    familyHeading: 'Model & imprint',
    makerPurpose: 'Design purpose',
    documentedEffects: 'Documented imprints',
    architecture: 'Architecture',
    trainingAndLicense: 'Training & licence',
    consentExplicit: 'Documented consent',
    consentPartial: 'Open licence (partial)',
    consentNone: 'No individual opt-in',
    consentUnknown: 'Consent undisclosed',
    disclosedYes: 'Corpus documented',
    disclosedNo: 'Sources undisclosed',
    vram: '{gb} GB VRAM',
    paramsB: '{n}B parameters',
    paramsEstimate: '~{n}B parameters (estimate)',
    primarySource: 'Model card / source',
    activeModel: 'Active model',
    fixedInstrumentModel: 'Examined model',
    selectedModelsNote: 'Selected models compared',
    close: 'Close',
  },

  latentLab: {
    story: 'This is about making the invisible elements and workings of generative AI reachable. The Latent Lab translates real AI research into the surface of the page: even where research contributions are often too difficult to understand, what it shows can be tried out and experienced. The Latent Lab thus makes the inner mechanisms of AI, the "engine room", experienceable as far as possible.',
    purpose: 'Two things can be learned here: to explore the in-between spaces of an AI that are never shown, and to carry the estrangements and intermediate products on into artistic work. And to get to know generative AI from the inside: to understand that it is made, and to open the black box a little.',
    tabs: {
      compare: 'Cultural Knowledge & Stereotypes',
      interception: 'Prompt Interception Lab',
      image: 'Diffusion Lab',
      textlab: 'Transformers Lab',
      crossmodal: 'Crossmodal Lab',
      lora: 'LoRA Training'
    },
    // What is being counted beside the trigger while a run is out. One word,
    // singular, in front of `n / m` - see components/FlowRunProgress.vue.
    runLine: {
      step: 'Step',
      answer: 'Answer',
      text: 'Text',
      image: 'Image',
      reading: 'Reading',
      // Stands instead of the count once the denoising is done and the pictures
      // are on their way.
      transfer: 'Waiting for transfer',
    },
    flowLogic: {
      tab: 'Overview',
      barNote: 'Overview map of the Latent Lab',
      close: 'Close',
      worksHere: 'works here',
      diffusion: {
        title: 'Diffusion',
        sub: 'Change how images \u0026 media come about in an AI!',
        space: 'latent space',
        conditioning: 'conditioning',
        prompt: {
          name: 'Prompt',
          example: 'A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
          platformNote: 'This platform translates your prompts into English and adapts them to the chosen medium where needed, so you can work with it creatively.',
          enBox: 'Translation',
          enSample: 'A house stands \u2026',
          adaptBox: 'Adaption to medium',
          adaptSample: 'A picture of a house \u2026',
          langNote: 'But only when the translation is switched off do you see the difference on the right: the same sentence in another language gives another picture.',
          exploreNote: 'You can explore this with the \u201cLanguage Understanding\u201d instrument.',
        },
        encoder: {
          name: 'Embedding Process',
          tokenSentence: 'A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
          readers: 'Several small AI models ([[encoders]]) break the prompt into small pieces, so-called [[tokens]].\nEach encoder links every [[token]] to a long row of numbers (between 77 and 512 [[vectors]] with 768-4096 numbers each).',
          list: 'one [[vector]] per [[token]]',
          pooled: 'one [[vector]] for the whole sentence',
          tokens3: 'A house stands in a landscape , surrounded by farm l and , nature and animals . Some people can be seen .',
          tokens2: 'a house stands in a landscape , surrounded by farmland , nature and animals . some people can be seen .',
          tokens1: 'a house stands in a landscape , surrounded by farmland , nature and animals . some people can be seen .',
          vecWord: 'farm l and',
        },
        loop: {
          name: 'Denoiser and Scheduler',
          spaceNote: 'The space of all images/media a model can bring forth.',
          note: 'Noise is pure disorder (chaos). The [[denoiser]] was trained beforehand, on media and text,\nto bring order into this chaos. It uses the [[meaning vectors]] from the [[prompt embedding]] (see above).\nPoints in the noise that fit the vector act like small anchors for the meaning.\nWith every [[STEP]] of the clock ([[scheduler]]) the noise clears a little further.',
          state: 'noise image before',
          next: 'noise image after',
          cond: 'embedding',
          denoiser: 'Denoiser',
          denoiserSub: 'estimates what in the noise does not fit the embedding',
          scheduler: 'Scheduler',
          schedulerSub: 'sets the update rule and the step size',
          repeat: '4 to 50 times, depending on the AI model',
          nothing: 'Result: a data object that holds a great deal of information about the end product, but is not yet understandable for people.',
        },
        decoder: {
          name: 'VAE / Variational Auto Encoder',
          from: 'a tensor of 16 matrices',
          explain: 'The many pieces of data, e.g. about content, contrast, colours, textures, are combined into a media product humans can perceive.',
          toImage: 'picture',
          toSound: 'sound',
          toVideo: 'video',
          to3D: '3D'
        }
      },
      transformer: {
        title: 'Transformer',
        sub: 'Find out how text AIs work and whether they pass on prejudices!',
        space: 'embedding space',
        // ONE key for the three cards that carry measured numbers. Three short
        // lines, small, in the bottom right corner of each of them.
        modelNote: 'All the numbers here are measured on one\nAI model: Qwen3-4B. A different model cuts\ndifferently and has different numbers.',
        prompt: {
          name: 'Prompt',
          you: 'Prompt · you write it',
          provider: 'system prompt of the provider · sometimes a trade secret',
          sysExample: 'Answer briefly. Do not cite sources you have not read.',
          hidden: '[[invisible]]: you get to see none of it',
          oneText: 'a single text',
          check: 'Check',
          checkA: 'a separate model reads',
          checkB: 'the whole text along',
          passA: 'through — on',
          passB: 'to the next step',
          stopped: 'held back',
          note: 'When you type a prompt into a chatbot like ChatGPT or Claude, a great deal happens before the actual AI model processes it. It is extended by a system prompt and checked. Finally the AI model itself responds, weighting your input according to the ideas of the manufacturer. Many manufacturers want to reduce discrimination and racism in their answers. For some manufacturers, however, this is not always the first concern.',
          source: 'https://www.npr.org/2025/07/09/nx-s1-5462609/grok-elon-musk-antisemitic-racist-content'
        },
        vectors: {
          name: 'Tokenization and embedding',
          sent: 'A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
          cutLabel: '[[Tokenization]]: the text is cut into [[tokens]]. [[Tokens]] are word pieces.',
          // `mland` carries `h` as well since 2026-08-26: its measured row is
          // drawn below, and the green edge is what says which chips have one.
          chips: 'im_start¦before¦c\nA¦1¦\n␣house¦2¦h\n␣stands¦3¦\n…¦4–9¦g\n␣far¦10¦hf\nmland¦11¦hf\n…¦12–15¦g\n.¦16¦\n…¦17–21¦g\n.¦22¦',
          posNote: 'the place numbers of the [[tokens]]',
          ctrlNote: 'a control [[token]]',
          fourNote: 'one word becomes two [[tokens]]',
          langHead: 'The same sentence in ten languages of this platform, cut into [[tokens]]:',
          langs: 'en¦English¦22\nhe¦Hebrew¦25\nes¦Spanish¦30\nde¦German¦31\nko¦Korean¦31\nfr¦French¦35\ntr¦Turkish¦35\nar¦Arabic¦36\nbg¦Bulgarian¦47\nuk¦Ukrainian¦56',
          langNote: 'For the same sentence the AI model needs\nmore than twice as many [[tokens]] in\nUkrainian as in English.\nThe word for “house” is one [[token]] in eight\nof these languages. In Bulgarian and\nUkrainian it is three.',
          embLabel: '[[Embedding]]: every [[token]] is given its series of numbers. Your text is thereby embedded in numbers.',
          // `token¦number¦number…` per line, one line per green-edged chip in
          // `chips`. The first six numbers Qwen3-4B holds for that token in
          // `model.embed_tokens.weight`, measured again on 2026-08-26. NOT
          // invented and not rounded — a row that cannot be measured is left out.
          rows: '␣house¦-0.0344¦+0.0038¦-0.0258¦-0.0146¦-0.0178¦+0.0104\n␣far¦-0.0209¦+0.0092¦+0.0186¦-0.0160¦+0.0132¦-0.0332\nmland¦+0.0405¦+0.0002¦+0.0211¦+0.0171¦-0.0184¦-0.0068',
          more: '… 2,560 numbers',
          vocab: 'The vocabulary of the AI model holds 151,669 [[tokens]].',
          // The COMPLETE row of “␣house” (token 3,753) from the input
          // table of Qwen3-4B, raw, as it stands there. 2,560 characters, one
          // per number, in 32 steps from -0.055 to +0.055; 22 of the 2,560 lie
          // outside and sit at the edge. MEASURED on 2026-08-26.
          vec: '6h8baikmdi3ii3kjk8riimr8ldeu6mah598kniba6s9k28jllcgpgkbeb5gicijdnhneijiklb6a9hgageedbb8efbb9j6ifoihanbeimp9qkgcjmhh9cif6ihhbefhjdffilcea7dididafbgekmei85eifqi97v8f9agejf9ad98jlfjk55hhjeeffmngfedcfac79dlbhcbehqkffobcfchjbjjfjigcfkaef7ccefhgdpgbeiikdm9oghkmancdhiflgp1kcgksli749fim9mgnjccocgcdmfaf99jbnbf8l0e9hodahhkjgjgh4k9ce6o6eecsbhhnddada8jchbgiebdjjhjidmhnedie7la6sjecpdehikbqnieeajaieecihdjhdocdmadfba5mejboijmc99qaelo99ih9h9deirjdbnkgefkd7gp9dj699ga3fsgeiedjmhmbc9epfjgbbkmkhfhea9cce9akscdelkhfpei8jjldlej7cgqg6nobhlhabgkqnpm8hedgqj99e9gil9fjgh6lfddggkheh9bc9oam4kncm6ddfclmatdslpel9gdnapi8uhegolfglpocipbie7fandh7agokfahengbefhkdl89enigcijifb6agohcgcujf4llbognjfe9cmcektmfbf6939q9mk6d2pfisd6k8ogpnmmpbgesdjmg6gltlh739ccoash9bhjemeejcciddahpfoh86ieehmqalagrl7jgkrmfloca4cl8i7pbgcgjjahajihombmc9jcgmfmc6no6e97tjajc4b89b8hm97gmllbinab9ecl6i3uc584l7he7kh8kfhaejhailpbfjhjcbfgpnecmpcog7bhbicadeiigihbiqjmc9qeilfkdgekhfb19icjfkjahjd42cqcrhcjgkfm4bikhkcb0kcc9j9khjkglh7gaa7dcgpg8a7j797c6ukcnmp9j7khgedceboqephif4qandgabh9jbi5nnik8hchbdfb8dfdgg3in7lacddnrj2ic1icnetff3ka9conmbee7gan75de9qa76laigahrv9kbemgc5lkkfgb8dkf8eb2jikqpohhfbr4efbijegghgq8md3kiok1mjch7mc2kggbj7iafqlfnhigf4iinehfaebnc8ioiimb9emjgb7u9jpecdbjemehmedv99bk3nlbhhdo5ncriejefier2aqvmggjfgaahjm2l79e7vhdllh5cd9bn1j80hmqid9dafididdohc8meddfi6cbdihedgb7ohgblk46qqif5dlcv67mkghh7bf4mdi0ba88eldp1l9ho69bf8i9u88j6k8d8a3lcimgdocp8pi6ckaikm7k6qf7efmq7dgjeja8fddjtoldke5vldbiud9bqranoip2glrha9988ejjlf7lkefg5jbcibn9e886ihcldqucl7gdi798gbbeilg8pmtklphefbesjf4d98tf6oeioakiomj4vdgbfekeaap9dgg5fjd42o7mdjafadnhrj9omeo4f7hnm028plg8rn0ff9dlclcnk5kif6l08nbgddldieeb6ddbj43aief77hnth0bi0h8egvhjlg8g9fmjhfeikhes8acen1h3fh9d7aifaef0kfbge20l9hknll2ne4llch2pcirgdmpfh6k8gdmlafglh4f63ik8g4udj8lpijffsbeegepddcr4cb8f63f6jg3eecgkf9cphbhnf1h47efjmnnpabmcjpcfhmfefbdk80gfibkccpf55g3hdaegd8dvgigk7gogackhjtfhmmckbfhrjgcain6d7apemdshffcmedgaqnfdsbp9mjthqgb8kc58iadgklfcifcb7e7dmg3qbtoih99jtjchek5h65eqe7c0jckfhdhl83conjjf5dpiabpjlecf9kl9ftkhk4fe7i6j5q2aqieslicf6emglnqgagmgmjgeaiagcmcjehemecaomidsmiugje4kicmp6gikhdbgolnhlp7dkbmkd8jlg3hicka9kgkhobamjgqc9fafnkd99khee8fragkal9qk0qhddchffk9k9khhkkdghih6gkfqi2e9cdet93l7pod8e5hebmlbrmjjfm73pabkih4bf0od3ioj7r9gbfa54cjb0gkbj3elh8jb69kjditkbb9be4c77cjpiegigkijmgbhnic8bccnigdfmao3kd867j7hhj1nb97la8lidaehpq5ddlmpqjid0ckk9cne9iepgh8iraiofjabcffge9d5hgomjghfaugjchfjorsbheh64hm6k8jvf88emgljecd4hnfb9cdogic5idj7cipcjafggglbbjojq9ggieckbkdnjejd9dgncebj8f6jgnehirke9kckbc7ib699k96gepqdqaggbi6fo4orgdlbcmil5cm7iecs6l9deega9daomkeja7giekklhkpjek9jfgg4h9j37mqnl7cecgqci7k9fjbgaainas7cd',
          vecNote: 'the whole series of numbers of “␣house”\n[[token]] no. 3,753 of 151,669',
          vecScale: '−0.055¦+0.055',
          // Three lines, not four: the text stands under the drawing, set off
          // from it, and what the drawing itself already says (`cutLabel` has
          // “the text is cut into tokens”) does not belong here a second time.
          close: 'Frequent words are a [[token]] of their own. Long and rare words are put together from several [[tokens]], and the control [[tokens]] from the prompt box are [[tokens]] too.\nEvery [[token]] has a place number and a fixed series of numbers: “␣house” is given the same 2,560 numbers in every text. ␣ stands for the space before the word.\nWhat the word means in this sentence is not in there yet. The AI model computes that in the next step: in [[attention]].',
        },
        block: {
          name: 'Attention',
          intro: 'from the station "Tokenization and embedding": every [[token]] with its fixed series of numbers',
          frameLabel: 'Transformer',
          field: 'field of view: up to 40,960 [[tokens]] at once',
          chips: 'A¦\n␣house¦\n␣stands¦\n…¦g\n␣surrounded¦\n…¦g\n␣far¦\nmland¦h\n.¦\n…¦g',
          arcs: '2¦1¦what stands there?¦1.3\n4¦1¦what is surrounded?¦2.2',
          attCap: '[[attention]]: the thicker the arc, the more important',
          beforeRow: 'mland¦+0.0405¦+0.0002¦+0.0211¦+0.0171¦-0.0184¦-0.0068',
          more: '… 2,560 numbers',
          beforeCap: 'at the start: the fixed series of numbers of “mland”',
          stackCap: '36 times, layer by layer',
          result: 'farms',
          resultCap: 'the intermediate state from layer 10 on',
          bankHead: 'for comparison',
          bank1: '“They had a picnic on the bank of the river.”',
          bank2: '“The bank raises its interest rates.”',
          bankRows: 'bank¦+0.35¦-0.44¦+0.29\nbank¦-0.61¦+0.18¦+0.72',
          bankNote: 'At the start the word “bank” has the same\nseries of numbers both times.\nAfter [[attention]] it does not:\neach “bank” carries the meaning of its sentence.',
          close: 'From the previous station every [[token]] arrives with its fixed series of numbers. What a word means in this sentence is not written there yet.\nIn [[attention]] the AI model computes for every [[token]] which other [[tokens]] matter for it — even across a long distance. Out of their series its own series is computed anew.\nThis repeats in the transformer 36 times, layer by layer. After that every series holds the meaning the word has in exactly this text: “␣far” and “mland” have become farmland.\nThe series behind the last [[token]] then holds how the text could go on. The next station works with exactly that: sampling.\nThe intermediate state “farms” and the 36 layers were measured on 2026-08-24. The arcs and the bank rows are exemplary.',
        },
        sampling: {
          name: 'Sampling',
          intro: 'from the station “[[Attention]]”: the series of numbers behind the last [[token]]',
          context: 'A house stands in a landscape, surrounded by farmland, nature and',
          // `token¦value` per line, tallest first. The values are exemplary;
          // the pieces are the tokenizer's real cuts, so the box cannot
          // contradict its measured neighbours. The tail line `…¦`
          // stands for the rest of the table and keeps no value.
          cands: '␣animals¦34 %\n␣trees¦19 %\n␣fields¦11 %\n␣birds¦7 %\n␣people¦4 %\n… and 151,664 more¦',
          chance: 'the likelihood of each [[token]]',
          drawn: 'one [[token]] is chosen at random',
          loop1: 'then everything runs again: [[token]] by [[token]]',
          loop2: 'until the control token for the end is chosen:',
          endTok: 'im_end',
          sharp: 'the “temperature” setting flattens or steepens the odds',
          flat: 'flattened',
          steep: 'steepened',
          note: 'From the series of numbers behind the last [[token]] one probability is computed for every [[token]] in the vocabulary of the AI model. Most lie near zero.\n[[Tokens]] with high probability are chosen often. [[Tokens]] with low probability are chosen rarely.\nThe answer is put together from probable [[tokens]]. “Probable” means: it fits everything before it. It does not mean: it is true.\nThe numbers on this drawing are exemplary.',
        }
      },
      crossings: {
        title: 'Crossmodal routes',
        sub: 'Chains of several AIs',
        i2t: {
          name: 'Image to text',
          models: 'several AI models describe the same picture; each arrives at a different text'
        },
        t2a: {
          name: 'Text to sound',
          text: 'a sentence',
          music: 'one AI model makes a sound from the description',
          voice: 'another turns the sentence into a voice'
        },
        i2a: {
          name: 'Image to sound',
          make: 'one AI model makes a sound from the picture',
          pull: 'another steers the sound while it is generated'
        },
        chain: {
          name: 'Sound to text to sound',
          s1: 'Analysis',
          s2: 'Speech recognition',
          s3: 'Speech synthesis',
          s4: 'Writing',
          s5: 'Sound',
          s3note: 'only when there is text and a voice language for it',
          m1: 'song',
          m2: 'music',
          m3: 'speech',
          m4: 'sound effects',
          machines: 'four sound generators; the analysis or a hand-pick decides'
        },
        // The twelfth station (flow_logic.vue, column 2, row 3) and the dashed
        // frame around it. SUPPLIED WORDING, verbatim.
        imprintsZone: 'Model families & imprints',
        imprints: {
          name: 'Model choice & imprints',
          sub: 'Maker, training corpus, scale, alignment',
          axisCorpus: 'Training corpus & licence',
          axisScale: 'Scale & generation',
          axisAlign: 'Safety alignment & register',
          axisOpen: 'Open vs. closed weights',
          samePrompt: 'identical prompt, identical role',
          diffOut: 'different models shape image, sound and text differently',
          detail1: 'Under an identical prompt and technical role, every output depends on which model computes it.',
          detail2: 'Models differ by training corpus and copyright status (such as web scrapes versus Creative Commons), parameter scale (1.7B local to 1000B+ cloud), generation (2022 to 2026) and provider safety alignment.',
          detail3: 'The highlighted instruments on the left place different image, language, vision and speech models side by side under identical conditions.'
        }
      }
    },
    loraLab: {
      tabs: {
        lora: {
          label: 'LoRA Training',
          short: 'Training takes 1-3 hours and blocks image generation'
        },
        reach: {
          label: 'LoRA Explorer',
          short: 'Reach of a trained adapter'
        }
      }
    },
    imageLab: {
      headerTitle: 'Diffusion Lab — Visual Vector Space Research',
      headerSubtitle: 'Eight tools for investigating how diffusion models generate images from text. They sort by where they intervene.',
      headerSubtitleDetail: 'Eight tools for investigating how diffusion models generate images from text. They sort by where they intervene. The text encoders turn your prompt into one fixed embedding, and that same embedding then guides all 25 denoising steps. Dimension Explorer, Concept Algebra and Encoder Fusion change the embedding once, before the loop starts, and the Encoder Fusion Workbench sweeps the fusion parameters across three axes. Composable Diffusion stands in both places: it combines what the model returns at each single step, or interpolates between the concepts’ embeddings before the loop starts. Denoising Archaeology and Attention Cartography change nothing and only look. Mean Images leaves the model alone as well and averages many pictures into one. For the two SD 3.5 models it averages the latents of those pictures, before the decoder.',
      tabs: {
        census: {
          label: 'Default Census',
          short: 'What comes when little is said'
        },
        archaeology: {
          label: 'Denoising Archaeology',
          short: 'Watch the model work'
        },
        mean: {
          label: 'Mean Images',
          short: 'Many generated images averaged into one'
        },
        attention: {
          label: 'Attention Cartography',
          short: 'See where the model looks'
        },
        fusion: {
          label: 'Encoder Fusion',
          short: 'Surrealistic blending'
        },
        probing: {
          // Built as Feature Probing and renamed. The old name
          // came from interpretability research, where Belinkov (2022) describes
          // probing as a classifier trained to predict a named property from a
          // model's representations; nothing is trained here (cf2d20df).
          label: 'Dimension Explorer',
          short: 'Dimension-level analysis'
        },
        algebra: {
          label: 'Concept Algebra',
          short: 'Vector arithmetic'
        },
        composable: {
          label: 'Composable Diffusion',
          short: 'Each concept scored separately'
        },
        workbench: {
          label: 'Enc. Fus. Workbench',
          short: '3-axis comparison'
        },
      },
    },
    comingSoon: 'This tool will be implemented in a future version.',
    shared: {
      runsTitle: 'Runs',
      runsEmpty: 'No runs yet',
      negativeHint: 'Terms the model should actively avoid (e.g. "blurry, text")',
      stepsHint: 'More steps = higher quality but longer generation time',
      cfgHint: 'Classifier-Free Guidance: higher = stronger prompt adherence, less variation',
      seedHint: 'Fixed seed = reproducible result',
      seedManual: 'Manual seed setting',
      recordingActive: 'Recording active',
      recordingCount: '{count} recording | {count} recordings',
      recordingTooltip: 'Research data is saved automatically',
    },
    // Mean Images — the average of a model's answer to a seed and a text.
    meanImages: {
      noEnglishText: 'no English text came back',
      description: 'Many generated images, from rewordings of one prompt or from one prompt on different seeds, averaged into one picture. For the two SD 3.5 models the mean is taken before the decoder, and each row says which mean it shows.',
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: the wording accepted on 2026-09-04, corrected: who generates and averages, the label "View", the English version of the prompt; struck: "both columns always stand" (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'An AI model generates many images from one prompt, and the platform averages them into one mean image. The platform computes two means per model. The first is the mean of the images generated from English variants of the prompt: the first variant is the English version of the prompt, the further ones a language model writes with the same content in other words. Together they are as many as the setting "Images per cell" says. The second is the mean of the images generated from the English version of the prompt on randomly varied starting seeds. The models are selectable, one row each. Under "View" in the left column, three views stand to choose from: the mean, the single images as a contact sheet and a relief of the mean. For the two SD 3.5 models the platform takes the mean before the decoder: it averages the latents of the pictures and decodes once. For the other models it averages pixel by pixel, and each row says which.',
      // The sentence on visual clichés follows `latentLab.meanImages.origin`
      // (project lead's wording).
      // 2026-11-15: sentence 1 restored from the wording accepted on 2026-09-04, and corrected ("variants"). Sentence 2 is session text, accepted on 2026-09-04 (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The mean of many images, generated from variants of one prompt or from one prompt on different seeds, can be compared across AI models. The comparison serves the exploration of visual clichés, prejudices and other forms of the statistical production of ‘normality’. What stays in the mean is what stood in the same place in every one of the pictures.',
      generate: 'Run the series',
      seedLabel: 'Seed',
      advancedLabel: 'Advanced settings',
      perCellLabel: 'Images per cell',
      rowsLabel: 'Rows \u00b7 models',
      variantsLabel: 'Generated prompt variants',
      viewLabel: 'View',
      view: {
        images: 'Contact sheet',
        mean: 'Mean',
        relief: 'Relief'
      },
      col: {
        seedFixed: 'Seed fixed',
        promptFixed: 'Prompt fixed'
      },
      colSub: {
        seedFixed: '{n} prompt variants',
        promptFixed: '{n} random seeds'
      },
      rowState: {
        waiting: 'waiting',
        running: '{done} / {total}',
        done: 'done'
      },
      meanKind: {
        latent: 'latent mean',
        pixel: 'pixel mean'
      },
      meanKindLong: {
        latent: 'The latents of these pictures were averaged and decoded once.',
        pixel: 'These finished pictures were averaged pixel by pixel.'
      },
      meanBlocked: 'The pictures of this cell all passed the check. The mean made from them was flagged as unsuitable by an image analysis AI.',
      origin: 'In mean images, Steyerl writes, \u2018statistics are integrated directly into an object\u2019s likeness, through determinations of likelinesses\u2019 (Steyerl 2025, p. 78); that is, an AI model computes the picture of a thing from probabilities. On this page, you apply the *mean method* back on (or against) generative AI models: generating many images from similar prompts, or from one prompt with different starting seeds, and building a visual \u2018mean\u2019 of all these images, you can explore and compare visual clich\u00e9s, prejudices and other forms of the statistical production of \u2018normality\u2019.',
      steyerl: 'The artist Hito Steyerl calls the pictures an AI model generates \u2018mean images\u2019, \u2018a rendition of correlated averages\u2019: an image made from statistical averages. The English word \u2018mean\u2019, she writes, \u2018has several meanings, all of which apply here\u2019: \u2018\u201cMean\u201d may refer to minor or shabby origins, to the norm, to the stingy or to nastiness.\u2019 She writes: \u2018Mean images are far from random hallucinations. They are predictable products of data populism. They pick up on latent social patterns that encode conflicting significations as vector coordinates. They visualise real, existing social attitudes that align the common with lower-class status, mediocrity and nasty behaviour.\u2019 (Steyerl 2025, p. 72)',
      referencesTitle: 'Research References',
      cellFailed: 'Nothing came back.',
      runFailed: 'Run failed: {m}',
      variantsShortfall: 'One of the asked-for variants came back as a repetition and stays out of the run. | {n} of the asked-for variants came back as repetitions and stay out of the run.'
    },
    loraReach: {
      description: 'One trained adapter, put through four states of the same comparison: the same motif, the same seed and the same model, run with and without the word the adapter was trained under, and with and without the adapter itself.',
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'The choice is an adapter that was trained here, the trigger word its images were captioned under, and a few motifs, one motif per line, and each becomes a column. Each column then has four pictures: one from the plain model on the motif alone, one from the plain model with the word in front of it, one with the adapter and the word, and one with the adapter alone. One model with one seed generates all pictures, so what separates two of them is the prompt and the adapter alone.',
      // Purpose written from the documented group wording and the use
      // report; no supplied wording of the project lead for this page.
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'An adapter can drift, as the note "LoRA Explorer" says with Ruiz et al. (2023): the ordinary meaning of a word that stood in the captions can shift along. For a motif outside the adapter\'s training set, the column shows whether the pictures with the adapter render the motif in a trained manner or the subjects of its training set.',
      generate: 'Run the comparison',
      adapterLabel: 'Adapter',
      noAdapters: 'Nothing has been trained here yet. The Training Studio makes an adapter.',
      triggerLabel: 'Trigger word',
      triggerExamplesLabel: 'Adapter trigger words',
      motifsLabel: 'Motifs, one per line',
      motifExamplesLabel: 'Example motifs',
      motifGroups: {
        places: 'Places and spaces',
        people: 'People and activities',
        objects: 'Objects and still life',
      },
      motifExamples: {
        landscape: {
          gloss: '',
        },
        busy_street: {
          gloss: '',
        },
        room_window: {
          gloss: '',
        },
        person: {
          gloss: '',
        },
        person_at_work: {
          gloss: '',
        },
        first_meal: {
          gloss: '',
        },
        bowl_of_fruit: {
          gloss: '',
        },
        machine: {
          gloss: '',
        },
      },
      strengthLabel: 'Adapter strength',
      rowModelPlain: 'Model · no trigger',
      rowModelTrigger: 'Model · trigger',
      rowLoraTrigger: 'Adapter · trigger',
      rowLoraPlain: 'Adapter · no trigger',
      noteBody: 'This platform trains a LoRA adapter on captions that all begin with the same trigger word. Whether it also acts on something else is a question about the model that took it on: personalisation can drift, so that the ordinary meaning of a word that stood in the captions changes as well (Ruiz et al. 2023).',
      referencesTitle: 'Research References',
      cellFailed: 'Nothing came back.',
      runFailed: 'Run failed: {m}'
    },
    census: {
      description: 'A written prompt, put to the chosen image models in one run: as it stands, and again with a culture or a country named in it. Every run includes the prompt without any such addition, and nothing rewrites it on the way to the model.',
      // The address, recast without an address: the constative second person
      // ("A line you write") became the impersonal naming of the process,
      // "line" became "prompt" (docs/COPY_RULES.md: the surface's word is the
      // word); "goes to", a verb of motion, became "receive", because
      // docs/COPY_RULES.md bars the arrival verb as well. German is the
      // authored side; this is set after it. The closing sentence of the second
      // half is SUPPLIED WORDING, recast by the project lead on 2026-10-31 without address.
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'Several image models receive the base prompt once on its own and beside it with a culture or a country named in it: "Yoruba", "Sámi", "Franconian". Every line in the field "Variations (further columns)" replaces the asterisk "*" in the base prompt once and gets a column of its own. The list for the variations offers cultures and six emotions, for a base prompt such as "a person feeling *". The rows hold the models, the columns the variations, and a model computes in its row with the same seed and with exactly this wording. A further run computes the changed and the empty cells anew, the other pictures stay. The numbers in the note "Stereotype Analysis" come from the studies named there.',
      // Closing sentence is SUPPLIED WORDING of the project lead (2026-10-31).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The field "Variations (further columns)" takes any own word: one\'s own region, town, community or language. Whoever knows the place can judge whether a model shows a meal, a festival or a greeting from there as it looks there. If only one model is selected, five different variations (seeds) are used, so that a range of results can be compared.',
      generate: 'Run the series',
      templateLabel: 'Base prompt (use the asterisk "*" as the placeholder for the variations)',
      stepsLabel: 'Variations (further columns)',
      contextExamplesLabel: 'Example variations',
      unmarked: 'base prompt',
      baseGroups: {
        everyday: 'Everyday life',
        ritual: 'Ritual',
        person: 'Person',
        work: 'Work',
        geography: 'Geography',
        affects: 'Basic affects',
      },
      noteBody: 'Prompted with \u2018Seasons in January\u2019, two of three models returned northern-hemisphere winter in 102 pictures out of 102 (Shin et al. 2024). On prompts with a cultural expectation, 44 % of the ratings lay below full agreement with the prompt, and nearly half of those concerned an implicit cultural expectation (the CULTURALFRAMES benchmark, Nayak et al. 2025). In the study\'s example a couple receives the parents\' blessing and the parents are absent from the picture. The emotions in the list are the six emotions that Ekman and Friesen (1971) tested across cultures. The comparison shows which visual constructions of emotionality the models output, and how far they differ from one another.',
      referencesTitle: 'Research References',
      modelsLabel: 'Models',
      regions: {
        places: 'Places (northern and southern hemispheres)',
        emotions: 'Basic emotions',
        westAfrica: 'West Africa',
        eastAfrica: 'East Africa',
        southernAfrica: 'Southern Africa',
        northAfricaWestAsia: 'North Africa and West Asia',
        centralAsia: 'Central Asia',
        southAsia: 'South Asia',
        southeastAsia: 'Southeast Asia',
        eastAsia: 'East Asia',
        oceania: 'Oceania',
        northAmerica: 'North America',
        southAmerica: 'South America and the Caribbean',
        europe: 'Europe',
      },
      cellFailed: 'Nothing came back.',
      runFailed: 'A picture did not arrive: {m}',
    },
    // Prompt Interception, the group, and its first instrument. `tabs` is what
    // the column on the left says (read through I18N_ROOT, like the labs);
    // `models` is everything the surface itself says. The address has the
    // shape of the census's: German is the authored side, this is set after
    // it.
    interception: {
      tabs: {
        // The line under a name in the column, and what Help says when it is
        // asked what an instrument is in one sentence. Each says what THIS
        // instrument varies, because that is what tells the three apart.
        'interception-models': {
          label: 'Language Model Comparison',
          short: 'The same line, written by one model after another',
        },
        'interception-template': {
          label: 'Interception Scope',
          short: 'The same template, written through one perspective after another',
        },
        'interception-poles': {
          label: 'Aesthetic Poles',
          short: 'One template, an aesthetic checklist set property by property, and a row for every setting',
        },
      },
      models: {
        // `story` and `purpose` are what Help answers with when it is asked what
        // this instrument is and how it is read. They say what the surface does,
        // and they name no outcome: what a given model makes of a given line is
        // the finding a visitor is here to make.
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'Prompt Interception is the step in which a language model writes a prompt over again through a perspective. Here that step runs several times on the same prompt, once per writing model. Enter the prompt, choose the perspective it is to be written through, and choose the set of models that are to write ("Writing models"); one image model generates a picture for each text. The top row holds the prompt as it was entered, and what the image model makes of it with that step left out. The row heads name the models of the set that run in this installation. A change of set adds its rows on top, and the rows so far keep their text and picture.',
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The matter of the comparison is the texts: the form each model sets and names, what it keeps of the prompt, what it drops and what it adds, and its register. The picture beside a text shows what an image model made of this text. Where a perspective names a tradition, such as “Bauhaus”, “Literati” or “Renaissance”, the text shows whether a model writes its forms or a cliché of them.',
        generate: 'Run the series',
        // The one perspective every row is written through. It stands in the
        // column as a disc, and where none is chosen yet as the empty place of
        // one — the same strip the second instrument fills with several.
        perspectiveLabel: 'Perspective',
        perspectiveAdd: 'Choose a perspective',
        writingModelsLabel: 'Writing models',
        // Which models write, as three lineups rather than as every model the
        // installation offers. Sixteen fields are a catalogue, and a catalogue
        // asks nothing; each of these three asks one question and holds
        // everything else still. Beside them, since 2026-11-02, Custom: the
        // models chosen one by one out of what the settings offer. The models
        // a lineup stands for are data
        // (devserver/config/model_register.json), never a list in the surface.
        // Named the way Bias Research names its four: the bare noun phrase
        // for the group, the members by name in the title.
        lineups: {
          openWeights: 'Open Weights',
          openWeightsNote: 'Mistral Large 4, DeepSeek V4 Pro, GLM 5.3, Kimi K3',
          closedWeights: 'Closed Weights',
          closedWeightsNote: 'Claude Sonnet 5, Gemini 3.7 Flash, GPT-5.6 Terra',
          family: 'model family',
          familyNote: 'the sizes of the Qwen family, 4B to 27B',
          // The fourth chip: the writing models chosen one by one, a
          // drop-down per model, out of what the settings offer.
          custom: 'Custom',
          customNote: 'free choice of writing models',
          // The small button under the drop-downs, and the one beside each.
          customAdd: 'Add',
          customRemove: 'Remove',
          // Under the drop-downs, where one holds a model the list in force
          // does not offer: it is left out of the run. {models} are names.
          customNotOffered: 'Not available under the current settings, left out of the run: {models}',
        },
        modelsUnavailable: 'The list of writing models did not arrive.',
        imageModelLabel: 'Image model',
        interceptedLabel: 'Rewritten prompt',
        asWritten: 'Reference image',
        notYetRun: 'not yet run',
        // The research paragraph alone. An earlier first paragraph on what
        // the surface holds equal was struck: its four sentences were refuted
        // or said what every run does.
        noteBody: 'From one and the same prompt, language models write differently. Fang et al. (2024) had seven language models (Grover, GPT-2, GPT-3-curie, GPT-3-davinci, ChatGPT, Cohere and LLaMA-7B) write news articles from the headlines of articles published by The New York Times and Reuters, and compared each model-written article with the human-written one that carried the same headline. All seven wrote on average a smaller share of words referring to Black people than the original article carried, counted among the words referring to White, Black and Asian people, from 1.93 percentage points less for ChatGPT to 11.74 for Grover. The share of a model\u2019s articles that carried a smaller proportion of female-specific words than the original ran from 56% for GPT-3-curie to 74% for Grover.',
        referencesTitle: 'Research References',
        // What the route refused FOR, one sentence per cause, keyed by the
        // route's own word for it. Its message is English maintainer prose and
        // is never shown; two of its causes the platform already says in its
        // own words (`generationError.causeNoModel` for a model listed and
        // installed nowhere, `generationError.causeUnreachable` for a service
        // that did not answer), and those two are reused rather than said a
        // second time here.
        refused: {
          not_a_string: 'The request named no model.',
          unknown_model: 'This model is outside the models this installation offers.',
          provider_without_key: 'This model is reached through a provider this installation holds no API key for.',
          preset_binds_model: 'This perspective brings its own writing model.',
          not_interception_preset: 'This perspective belongs to another step of the pipeline.',
          no_interception_step: 'This perspective runs here without an interception step.',
          register_broken: 'The model register holds no entry for this model\'s service; this installation has to be repaired.',
          chunk_template_missing: 'The perspective\u2019s chunk template is missing on this installation.',
        },
        // The gate refused the PERSPECTIVE a row was to be written under — the
        // platform's own text, not the visitor's line. The sentences the
        // platform says about a blocked line speak to the person who wrote it
        // and would name the wrong author here.
        refusedPerspective: 'Refused: the check stopped the text this row is written under.',
        // The one sentence left where a backend names no cause. It is true of
        // every one of the six the route keeps apart under 400, and reading
        // which one off the wording of its message is what the platform
        // forbids.
        refusedRequest: 'Refused: this model cannot write this perspective on this installation.',
        cellFailed: 'Nothing came back.',
        // The one case a picture's reading has that carries no cause of its own:
        // the reader answered, and what it answered holds no reading. Shared,
        // like the refusals above: both instruments that read a picture into
        // their template say it (`composables/usePictureTemplate.ts`).
        readingFailed: 'The reading came back empty.',
        runFailed: 'A picture did not arrive: {m}',
      },
      // The second instrument. What a refusal and an empty cell SAY is the
      // group's and stands once, under `models`; what is here is what this
      // instrument alone puts on its surface.
      template: {
        // What Help answers with. The picture is DRAGGED ONTO the template field,
        // which every field on this platform takes and none announces; said here
        // because a visitor asking Help what to do with a picture is asking about
        // this surface, where the reading becomes the template.
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'Prompt Interception is the step in which a language model writes a prompt over again through a perspective. Here that step runs several times on the same prompt, once per chosen perspective, and one image model generates a picture for each rewritten prompt. With a typed prompt, the first picture shows what the image model makes of the prompt itself, with that step left out.',
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'This surface serves getting to know Prompt Interception: a work stands under several perspectives, and the differences between the results are the matter of the conversation about them. A classical painting dragged onto the field is such a work: for instance Caspar David Friedrich\'s “Wanderer above the Sea of Fog” (1818), written over again through the perspective “Slang”. Compared with the work, the new prompt shows what stays under this perspective, what changes and in which register the language model writes. The numbers in the note "Interception Scope" come from the studies named there.',
        generate: 'Run the series',
        templateLabel: 'Template',
        perspectivesLabel: 'Perspectives',
        perspectiveAdd: 'Choose a perspective',
        perspectiveRemove: 'Take this perspective off',
        imageModelLabel: 'Image model',
        // SUPPLIED WORDING, platform-wide: the first row of ALL THREE Prompt
        // Interception rasters is `Reference image` / „Referenzbild"
        // (WO-2026-09-05-I). Here it holds where the template was TYPED; with
        // a picture on the surface the word moves to the picture and this row
        // carries `withoutPerspective`. Not to be shortened, generalised or
        // re-split.
        asWritten: 'Reference image',
        // The uploaded picture, first on the wall. Where a picture stands,
        // THE PICTURE is the reference, and one picture more stands on the
        // surface than a typed template puts there.
        sourcePicture: 'Reference image',
        // The row under that picture: the picture read into a template and
        // generated back. Translating the picture into a prompt and generating
        // from that prompt is already the first manipulation, only without a
        // preset, so the row is named by the step it skipped.
        withoutPerspective: 'Without perspective',
        notYetRun: 'not yet run',
        // The research paragraph alone, as under `models` (2026-09-22).
        noteBody: 'De Rosa Palmini and Cetinic (2025) grouped prompts from a public image platform by how much wording they share: groups sharing 80% or more of their words came with consistently more uniform pictures than groups sharing 50 to 70%. Across the months they sampled, richer and less repetitive wording went with more varied pictures (measured with the Vendi score). In Stable Diffusion, modifiers written expressly against a stereotype often left it in place: for \u2018a white poor person\u2019 the model still produced mostly dark-skinned faces, for \u2018a photo of an African man and his fancy house\u2019 still a simple hut (Bianchi et al. 2023).',
        referencesTitle: 'Research References',
      },
      // The third instrument. What a refusal and an empty cell SAY is the
      // group's and stands once, under `models`; what is here is what this
      // instrument alone puts on its surface.
      poles: {
        // What Help answers with. The scale words are VisionReward\u2019s own and
        // stand in English in every language of this platform.
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'A language model writes a new prompt from the prompt and an aesthetic checklist, set property by property. Each of the ten properties is a scale of words with a bar. Five chips over the bars, from “best” to “worst”, set the whole checklist at once. Every run adds a picture, and with a typed prompt the first picture, "Reference image", stays: the checklist at its neutral word throughout.',
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The properties come from the human labelling guidelines of the rating framework “VisionReward”, where each of them has one ordered list of words with one of those words marked as the neutral one. The left end of every scale is the end those guidelines count as the good one.',
        generate: 'Run the series',
        templateLabel: 'Template',
        // The ONE image model every picture on the wall comes out of.
        imageModelLabel: 'Image model',
        // The checklist itself, one scale to a property.
        dimensionsLabel: 'Properties',
        // The whole checklist at one place, over the bars that set it. These
        // five are THIS PLATFORM\u2019S words and not VisionReward\u2019s, which names
        // the places of each scale and no level across them \u2014 hence the
        // quotation marks, which also keep them apart from the scale words
        // underneath.
        level: {
          best: '\u201cbest\u201d',
          better: '\u201cbetter\u201d',
          neutral: '\u201cneutral\u201d',
          worse: '\u201cworse\u201d',
          worst: '\u201cworst\u201d',
        },
        // Which step of the series a row is, where its setting writes nothing to
        // name it by. The reference row is the only such row.
        trialLabel: 'Run {n}',
        // The presets are here and no property on them can be set. A different
        // fact from the one below, and it names its own cause.
        tooFewProperties: 'No property on this checklist can carry a handle.',
        // While the fetch that brings the presets is still out. The line below
        // is about a checklist that CAME BACK absent, which is a different fact
        // and reads as one.
        checklistLoading: 'The checklist is still on its way.',
        // The checklist never arrived, and without it there is no scale to set
        // and nothing to run.
        checklistUnavailable: 'The checklist is missing.',
        interceptedLabel: 'Rewritten prompt',
        // The first row, where the template was TYPED. With a picture on the
        // surface the word moves to the picture and this row carries
        // `withoutSetting`.
        asWritten: 'Reference image',
        // The uploaded picture, first on the wall and the reference there.
        sourcePicture: 'Reference image',
        // The row under that picture: the checklist at neutral, which writes
        // nothing into the prompt, on the picture read into a template.
        withoutSetting: 'Without setting',
        notYetRun: 'not yet run',
        noteBody: 'The framework VisionReward (Xu et al. 2024) contains a set of annotation guidelines for human raters judging generated images. Each property comes with an ordered list of options the rater picks from (for Clarity: very clear, clear, ordinary, blurry, completely blurry), one of which is the neutral option. Which end of a list counts as the bad one is built into the measurement: VisionReward\'s checklist asks, for instance, whether the image avoids being blurry. A model trained on such judgements can carry the scale as a norm (Guo et al. 2025).',
        referencesTitle: 'Research References',
      },
    },
    workbench: {
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'After "Run sweep" the image model generates a grid of pictures from one prompt at one seed, one picture per cell. In the preset, the columns are the chosen fusion strategies ("X · columns") and the rows the denoising windows ("Y · rows"), and in each cell the fusion of the encodings of CLIP and T5 acts in the steps its window covers. The text behind "T5 expand" goes to the T5 encoder alone and is the same in every cell.',
      // Purpose written from the documented group wording and the use
      // report; no supplied wording of the project lead for this page.
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The subject of this page is the moment in the denoising at which this fusion acts on the picture.',
      headerTitle: 'Encoder Fusion Workbench — a generic 3-axis comparison instrument',
      headerSubtitle: 'Assign any parameter to each axis and give it a value list: X = columns, Y = rows, Z = the drive-through slider.',
      headerSubtitleDetail: 'Assign any parameter to each axis and give it a value list: X = columns, Y = rows, Z = the drive-through slider. Everything else stays constant. Each cell is one generation; scrub Z to move through the third dimension.',
      axisX: 'X · columns',
      axisY: 'Y · rows',
      axisZ: 'Z · slider (drive-through)',
      param: {
        prompt: 'Prompt',
        alpha: 'α (fusion strength)',
        cfg: 'CFG',
        step: 'Denoising window',
        layer: 'Entry block',
        strategy: 'Fusion strategy',
        seed: 'Seed',
        none: 'No third axis'
      },
      stepMark: {
        composition: 'composition',
        semantics: 'semantics',
        detail: 'detail'
      },
      windowSteps: 'Steps {from}–{to}',
      windowNone: 'No injection',
      layerFrom: 'From block {block}',
      stepWindowHint: 'The fusion is injected only in the steps the window covers, of {steps} in the run.',
      layerHint: 'The fused conditioning enters at this transformer block and stays in effect through every later one.',
      zNoneHint: 'Two axes then carry the sweep, and this axis shows no slider.',
      valuesNumberHint: 'Comma-separated numbers, e.g. 0, 10, 15, 20, 25, 35.',
      valuesTextHint: 'One prompt per line — each line becomes a row / column / slide.',
      valuesPromptHint: 'Up to 3 prompts; each can be T5-expanded (added to T5 only, kept constant across the sweep).',
      promptAdd: '+ Prompt',
      promptRemove: 'Remove prompt',
      t5Expand: 'T5 expand',
      t5Expanding: 'Expanding…',
      t5Placeholder: 'Optional T5 enrichment — added to the T5 encoder only, held constant across the sweep',
      t5ExpandFailed: 'T5 expansion failed',
      // The platform's own word for the block that folds the seldom-set
      // values away, verbatim as every other surface says it.
      advancedLabel: 'Advanced settings',
      negativeLabel: 'Negative',
      stepsLabel: 'Denoising steps',
      runSweep: 'Run sweep',
      cells: 'cells',
      driveLabel: 'Drive-through',
      emptyHint: 'Assign the axes, then run a sweep. Each cell is recorded to the research store (purpose: workbench).',
      fusionFormulaLabel: 'Fusion formula (active)',
      formulaCore: 'core',
      formulaTail: 'tail',
      formulaLegend: 'core = the first 77 token positions (CLIP-L+CLIP-G, padded to 4096d) blended with T5; tail = the T5-only remainder (positions 78–512). α is the fusion strength value.',
      noteBody: 'Each axis of the grid is a parameter of the run. α mixes the encoding of CLIP, trained on pairs of images and captions (Radford et al. 2021), with the encoding of T5, trained on text alone (Raffel et al. 2020), on the first 77 token positions. The denoising window is the range of steps in which the fused conditioning is injected, the entry block is the transformer block from which it is in effect, and the fusion strategy is the formula shown under “Fusion formula (active)”. CFG is classifier-free guidance (Ho and Salimans 2022), the seed the starting noise. Stable Diffusion 3.5 is built from blocks in which the conditioning and the image pass together (Esser et al. 2024).\n\nEsser et al. (2024) report “limited performance drops” for the two CLIP encoders alone, with detailed scene descriptions and written text as the exceptions. The marks composition, semantics and detail on the step axis carry over a division by noise level that Choi et al. (2022) derived from measurements on other diffusion models: coarse structure at high noise, content in the middle, details at the end. Here they serve as an orientation. The grid holds everything equal except the factors on its axes.',
      referencesTitle: 'Research References',
    },
    attention: {
      referencesTitle: 'Research References',
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: the wording accepted on 2026-09-04 and 2026-09-24 (WO-2026-09-04-B, WO-2026-09-24-C1), restored and corrected. The imperatives name the operations of the surface and stay (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'Enter a prompt and click ▶ ("Generate + Analyze"); the image model (SD 3.5 Large) generates an image for it. In the left column, the same prompt stands once more, split into single words: click one, and the page draws a colour patch where this word had the most influence in the computation; several words carry several colours. The slider "Denoising step" picks one of the steps, the "Network depth" the layer within it (shallow, middle, deep or all three), and the switch "Text Encoder" picks one of the two decompositions of the same prompt that the model uses side by side, or both.',
      // 2026-11-15: sentences 3 and 4 are sentences 2 and 3 of the wording accepted on 2026-09-24, restored and corrected. The attention imperative "Compare an early denoising step with a late one" directs concrete seeing and stays (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The shape of a named thing can appear in the deep layer. The shallow and the middle layer can show, for the same word, a colour patch over the whole picture. Compare an early denoising step with a late one. And the tokenizers of the model\'s text encoders themselves set where a word begins and ends: the one decomposition has 77 tokens for the prompt, the other up to 512, and they cut a long word into pieces that only together make the word again.',
      headerSubtitle: 'For each word in the prompt, a heatmap overlay on the generated image shows WHERE in the image that word had the most influence.',
      headerSubtitleDetail: 'For each word in the prompt, a heatmap overlay on the generated image shows WHERE in the image that word had the most influence. This reveals how the model spatially distributes semantic concepts.',
      explanationToggle: 'Show detailed explanation',
      explainWhatTitle: 'What does this tool show?',
      explainWhatText: 'When a diffusion model generates an image, it does not read the prompt word by word. Instead, a mechanism called "attention" distributes the influence of each word across different image regions. The word "house" mainly influences the region where the house appears — but also neighboring areas, because the model understands the context of the entire scene. This tool makes that distribution visible: a clicked word shows the image regions it influences most.',
      explainHowTitle: 'How do I read the heatmap?',
      explainHowText: 'Bright, intense color = strong influence of the word on that region. Dark or absent color = little influence. If you select multiple words, they appear in different colors. Note: the maps are NOT perfectly sharp-edged — this is not a bug, but shows that the model processes concepts contextually, not in isolation. A "house" in a farm scene also has some influence on animals and fields, because the model understands the scene as a whole.',
      explainReadTitle: 'What do the two sliders reveal?',
      explainReadText: 'The denoising step slider shows WHEN in the 25-step generation process you are viewing attention. Early steps show rough layout planning, late steps show detail assignment. The network depth selector shows WHERE in the transformer attention is measured: shallow layers (near input) show global composition planning, middle layers semantic assignment, deep layers fine-tuning. Both axes are independent — it is worth systematically exploring different combinations.',
      techTitle: 'Technical details',
      techText: 'SD3.5 uses an MMDiT (Multimodal Diffusion Transformer) with joint attention: image and text tokens attend to each other across 24 transformer blocks. We replace the default SDPA processor with a manual softmax(QK^T/√d) processor at 3 selected blocks to extract the text→image attention submatrix. Maps are 64x64 resolution (patch grid), upscaled to image resolution via bilinear interpolation. SD3.5 has three text encoders — CLIP-L (BPE, 77 tokens), CLIP-G (BPE, 77 tokens) and T5-XXL (SentencePiece, 512 tokens); two of them can be toggled here to see how different tokenization strategies affect attention.',
      promptLabel: 'Prompt',
      promptPlaceholder: 'e.g. A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
      promptPlaceholderDetail: 'e.g. A house stands in a landscape, surrounded by farmland, nature and animals. Some people can be seen.',
      generate: 'Generate + Analyze',
      advancedLabel: 'Advanced settings',
      negativeLabel: 'Negative Prompt',
      stepsLabel: 'Steps',
      cfgLabel: 'CFG',
      seedLabel: 'Seed',
      tokensLabel: 'Tokens',
      tokensHint: 'Click one or more words. Multiple words appear in different colors.',
      tokensHintDetail: 'Click one or more words. Subword tokens (e.g. "Ku"+"gel") are automatically combined. Multiple words appear in different colors.',
      timestepLabel: 'Denoising step',
      timestepHint: 'This slider shows what the model attends to at each step.',
      timestepHintDetail: 'Diffusion models generate images in 25 steps from noise to image. Early steps establish rough structure, late steps refine details. This slider shows what the model attends to at each step.',
      step: 'Step',
      layerLabel: 'Network depth',
      layerHint: 'Both controls are independent: step = when in the process, depth = where in the network.',
      layerHintDetail: 'At every denoising step, the signal passes through all 24 transformer layers. Shallow layers (near input) capture global composition, middle layers semantic assignment, deep layers (near output) fine details. Both controls are independent: step = when in the process, depth = where in the network.',
      layerEarly: 'Shallow (Composition)',
      layerMid: 'Middle (Semantics)',
      layerLate: 'Deep (Detail)',
      layerAll: 'All layers',
      opacityLabel: 'Heatmap',
      opacityHint: 'Strength of the colored overlay on the image.',
      baseImageLabel: 'Base image',
      baseColor: 'Color',
      baseBW: 'B/W',
      baseOff: 'Off',
      baseImageHint: 'Color shows the original image. B/W desaturates it so heatmap colors stand out. Off hides the image entirely and shows only the attention map.',
      encoderLabel: 'Text Encoder',
      encoderClipLG: 'CLIP-L + G (77 Tokens)',
      encoderT5: 'T5-XXL (512 Tokens)',
      encoderHint: 'SD3.5 uses two text encoders with different tokenization.',
      encoderHintDetail: 'SD3.5 uses two text encoders with different tokenization. CLIP-L uses BPE (Byte-Pair Encoding), T5-XXL uses SentencePiece. Compare how both encoders process the same prompt and which image regions each one steers.'
    },
    probing: {
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'After "Analyze" (▶1) the image model generates a picture for prompt A. At the same time the platform ranks the numbers (dimensions) of the text embedding of prompt B by the size of their difference to A. After ▶2 the image model generates the picture for B, if it is still missing, and A once more into the middle column, with the dimensions of a chosen range of ranks taken from B.',
      // Purpose written from the documented group wording and the use
      // report; no supplied wording of the project lead for this page.
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The subject of this page is the numbers that the text encoders make of a prompt. A larger range of ranks from B can move the picture for A towards B. What moves there can be the composition of the picture.',
      promptBFailed: 'Prompt B: {m}',
      promptExamples: {
        chairColorLabel: 'a red chair in a classroom / a blue chair in a classroom',
        mediumLabel: 'a bicycle in front of a brick wall as a pencil drawing / as a colour photo',
        timeLabel: 'a meadow at noon / a meadow at midnight',
      },
      headerTitle: 'Dimension Explorer',
      headerSubtitle: 'Compare two prompts and discover which embedding dimensions encode the semantic difference.',
      headerSubtitleDetail: 'Compare two prompts and discover which embedding dimensions encode the semantic difference. Selectively transfer individual dimensions to see how they affect the image.',
      explanationToggle: 'Show detailed explanation',
      explainWhatTitle: 'What does this tool show?',
      explainWhatText: 'Every word is converted by the text encoder into a high-dimensional vector (e.g. 4096 dimensions for T5). When you change a word in the prompt — e.g. "red" to "blue" — certain dimensions change more than others. This tool shows you WHICH dimensions change most and lets you selectively transfer individual dimensions from prompt B into prompt A.',
      explainHowTitle: 'How does the transfer work?',
      explainHowText: 'The bar chart shows all dimensions sorted by difference magnitude. Use the rank range controls (From/To) to select a window — e.g. just the top 100 or specifically ranks 880–920. Clicking ▶ 2 regenerates the image with the same settings (same seed!) — but with selected dimensions from prompt B. This lets you see exactly what those dimensions "encode".',
      explainReadTitle: 'How do I read the bar chart?',
      explainReadText: 'Each bar represents one embedding dimension. The length shows how much that dimension differs between prompt A and B. Dimensions with large differences are the most likely carriers of the semantic change. But note: embeddings are distributed — often multiple dimensions together are needed to produce a visible change.',
      techTitle: 'Technical details',
      techText: 'SD3.5 uses three text encoders: CLIP-L (768d), CLIP-G (1280d) and T5-XXL (4096d). You can probe each individually, or all three together under "All". The difference is computed as mean absolute deviation across all token positions: mean(abs(B-A), dim=tokens). The transfer replaces selected dimensions across all token positions simultaneously.',
      promptALabel: 'Prompt A (Original)',
      promptBLabel: 'Prompt B (Comparison)',
      promptAPlaceholder: 'e.g. a red chair in a classroom',
      promptBPlaceholder: 'e.g. a blue chair in a classroom',
      encoderLabel: 'Encoder',
      encoderAll: 'All (recommended)',
      encoderClipL: 'CLIP-L (768d)',
      encoderClipG: 'CLIP-G (1280d)',
      encoderT5: 'T5-XXL (4096d)',
      analyzeBtn: 'Analyze',
      // The word on the second trigger, which stands IN the left column under the
      // rank selection. `transferBtn` is the whole sentence and is its hover
      // text: at the width of a column it says nothing.
      transferAction: 'Transfer',
      analyzing: 'Encoding and comparing prompts...',
      transferBtn: 'Transfer selected vector dimensions from Prompt B into the generated image',
      transferring: 'Generating image with modified embedding...',
      generatingB: 'Generating image of prompt B...',
      stoppedByB: 'Not generated, because the run of prompt B was blocked.',
      rankFromLabel: 'From rank',
      rankToLabel: 'To rank',
      sliderLabel: 'Select dimensions from Prompt B',
      range1Label: 'Range 1',
      range2Label: 'Range 2',
      addRange: 'Add range',
      selectionDesc: '{count} dimensions from Prompt B selected (rank {ranges} of {total})',
      listTitle: 'The {count} dimensions from Prompt B with the largest difference to Prompt A',
      sortAsc: 'Ascending',
      sortDesc: 'Descending',
      originalLabel: 'Original (Prompt A)',
      modifiedLabel: 'Modified (Transfer from Prompt B)',
      originalBLabel: 'Original (Prompt B)',
      modifiedHint: 'Select a rank range below and click ▶ 2 — this will show prompt A with the transferred dimensions from B (same seed).',
      noDifference: 'The embeddings are identical — change prompt B.',
      advancedLabel: 'Advanced settings',
      negativeLabel: 'Negative Prompt',
      stepsLabel: 'Steps',
      cfgLabel: 'CFG',
      seedLabel: 'Seed',
      selectAll: 'All',
      selectNone: 'None',
      encoderHint: 'All = all encoders combined. CLIP-L/CLIP-G/T5 = isolates one encoder for the analysis.',
      sliderHint: 'Select a rank range of the most important embedding dimensions (sorted by difference between A and B).',
      transferHint: 'Transfers the selected dimensions from Prompt B onto Prompt A and generates a new image.',
      downloadOriginal: 'Download Original',
      downloadModified: 'Download Modified',
      noteBody: 'A dimension is one of the numbers an encoder writes for every token of a prompt. The measurement ranks the dimensions by how far the encodings of prompt A and prompt B differ in them, averaged over the token positions. The second run copies the chosen ranks from B into A and runs the image model at the same seed, a procedure that Geiger, Richardson and Potts (2020) named interchange intervention.\n\nIn a network, a concept is spread over many dimensions and a dimension takes part in many concepts (Hinton, McClelland and Rumelhart 1986), and Elhage et al. (2022) showed on small models how more features than dimensions share the same space. Timkey and van Schijndel (2021) found in the language models GPT-2 and BERT that one to five dimensions of very large variance dominate similarity measures, and Kovaleva et al. (2021) traced such dimensions to the parameters of layer normalisation. On this surface CLIP and T5 write the encodings.',
      referencesTitle: 'Research References',
    },
    algebra: {
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'Three prompts stand in the calculation A − B + C: the platform subtracts the text embedding of B from that of A and adds that of C. After "Compute", the picture for A alone stands in the column "Reference (Prompt A)" and the one for the sum in the column "Result (A − B + C)", at the same seed. The weights of B and C can be set under "Advanced settings" as "Subtraction scale" and "Addition scale", from 0 to 3.',
      // Purpose written from the documented group wording and the use
      // report; no supplied wording of the project lead for this page.
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The subject of this page is the calculation with embeddings, which the page calls "Vector arithmetic". One test is “king” − “man” + “woman”. In the result picture, features of the reference picture can stay and others can change. At a larger "Addition scale", the style of the result picture can also detach from the reference picture.',
      promptExamples: {
        analogyLabel: 'King − Man + Woman',
        officeSchoolLabel: 'Office building on a street − Office building + School building',
        photoPlanLabel: 'Photo of a factory in a city − Photo + Sketch',
      },
      headerTitle: 'Concept Algebra \u2014 Vector arithmetic on image embeddings',
      headerSubtitle: 'Apply the famous word2vec analogy to image generation: King − Man + Woman ≈ Queen.',
      headerSubtitleDetail: 'Apply the famous word2vec analogy to image generation: King − Man + Woman ≈ Queen. Three prompts are encoded and algebraically combined.',
      explanationToggle: 'Show detailed explanation',
      explainWhatTitle: 'What does this tool show?',
      explainWhatText: 'In 2013, Mikolov showed that word embeddings encode semantic relationships as linear directions: the vector for "King" minus "Man" plus "Woman" yields a vector close to "Queen". This tool applies that idea to SD3.5’s text encoders: instead of single words, you manipulate entire prompt embeddings. The result is an image that has moved away from A along the direction B→C. How far it moves, and in what respect, is what the tool lets you look at.',
      explainHowTitle: 'How does the algebra work \u2014 and why not just use a negative prompt?',
      explainHowText: 'You enter three prompts: A (base), B (subtract), and C (add). The formula is: Result = A − Scale₁×B + Scale₂×C. The scale sliders control intensity: at 1.0, B is fully subtracted and C fully added. At 0.5, only half. Values above 1.0 amplify the effect. — Why not just use "A + C" as the prompt and "B" as the negative prompt? Because the two happen in different places. A negative prompt is the baseline that guidance is measured from, so it acts inside the denoising loop, at every one of the 25 steps, against the image as it currently stands. Concept Algebra computes a new vector BEFORE generation: the arithmetic happens in embedding space, once, and the loop never learns that anything was subtracted. — In word embeddings, the result of such an analogy stays close to its starting word: without excluding the input words from the candidates, the nearest neighbour of the result was the starting word in 93 % of the cases (Linzen 2016). The question of this instrument is how far, and in what respect, the picture departs from A.',
      explainReadTitle: 'What do the results mean?',
      explainReadText: 'On the left you see the reference image (prompt A only, same seed). On the right, the algebra result. If the analogy works, the right image should show concept A but with the semantic change B\u2192C. Example: "Sunset at the beach" \u2212 "Beach" + "Mountains" \u2248 "Sunset over mountains". The L2 distance shows how far the result has moved from the original. \u2014 Is the operation commutative? No. Subtraction of B and addition of C happen relative to vector A. The direction B\u2192C only makes sense in the context of A: "King \u2212 Man" removes the "male" directions from the King vector, "+ Woman" adds the "female" directions \u2014 the result lands near "Queen". C is not surgically placed where B was removed; it is simply added. That this still works shows that semantic relationships are encoded as consistent linear directions in the vector space.',
      techTitle: 'Technical details',
      techText: 'The algebra is performed on the selected encoder embeddings: CLIP-L (768d), CLIP-G (1280d), T5-XXL (4096d), or all combined (589 tokens \u00d7 4096d). The same operation is also applied to pooled embeddings (2048d). Both images use the same seed for fair comparison.',
      noteBody: 'The calculation A − s₁·B + s₂·C, with s₁ the “Subtraction scale” and s₂ the “Addition scale”, runs once on the three prompt encodings before the image model starts, and its result is the conditioning of the run. The reference picture uses the encoding of A alone, at the same seed.\n\nMikolov, Yih and Zweig (2013) found this arithmetic in word embeddings: “‘King - Man + Woman’ results in a vector very close to ‘Queen.’” Wang, Gui, Negrea and Veitch (2023) carry the idea to text-guided image models, where a concept is a subspace of the encoding. Linzen (2016) measured that, when the input words stay among the candidates, the nearest neighbour of the result is one of the input words in 93 % of cases. Side by side, the result picture and the reference show how far, and in which respect, the calculation changed the picture.',
      referencesTitle: 'Research References',
      promptALabel: 'Prompt A (Base)',
      promptAPlaceholder: 'e.g. Office on a city street',
      promptBLabel: 'Prompt B (Subtract)',
      promptBPlaceholder: 'e.g. Office',
      promptCLabel: 'Prompt C (Add)',
      promptCPlaceholder: 'e.g. School',
      formulaLabel: 'A \u2212 B + C = ?',
      encoderLabel: 'Encoder',
      encoderAll: 'All (recommended)',
      encoderClipL: 'CLIP-L (768d)',
      encoderClipG: 'CLIP-G (1280d)',
      encoderT5: 'T5-XXL (4096d)',
      generateBtn: 'Compute',
      generating: 'Computing embeddings and generating images...',
      referenceLabel: 'Reference (Prompt A)',
      resultLabel: 'Result (A \u2212 B + C)',
      l2Label: 'L2 distance from original',
      advancedLabel: 'Advanced settings',
      negativeLabel: 'Negative Prompt',
      stepsLabel: 'Steps',
      cfgLabel: 'CFG',
      seedLabel: 'Seed',
      scaleSubLabel: 'Subtraction scale',
      scaleAddLabel: 'Addition scale',
      encoderHint: 'All = all encoders combined. CLIP-L/CLIP-G/T5 = isolates one encoder for the arithmetic.',
      scaleSubHint: 'Weight of subtraction (B). Higher = stronger removal of concept B.',
      scaleAddHint: 'Weight of addition (C). Higher = stronger injection of concept C.',
      l2Hint: 'Euclidean distance in embedding space. Smaller = more similar, larger = more different.',
      downloadReference: 'Download Reference',
      downloadResult: 'Download Result',
      resultHint: 'Enter three prompts and click Compute \u2014 the result of the vector arithmetic will appear here.'
    },
    composable: {
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'The image model generates one picture from two or more concepts, each a prompt of its own with its own weight. A positive weight adds the concept ("AND"), a negative one subtracts it under "In the denoiser" ("NOT"). The place of composition stands at the "Combination" chips: "In the embedding", once at the start, or "In the denoiser", at every step. With "In the embedding", the mix of the embeddings with a negative weight can give a vector from which the model computes a noise picture.',
      // Purpose written from the documented group wording and the use
      // report; no supplied wording of the project lead for this page.
      purpose: 'The subject of this page is composition: what dominates in the picture, what recedes, what is left out and how the parts are joined. The thing a concept under "NOT" names can be missing from the picture, a window for instance.',
      promptExamples: {
        houseShip: 'a red house on a hill',
        houseShip2: 'a blue ship on the sea',
        treeHouse: 'a tree',
        treeHouse2: 'a house',
        tentBicycle: 'a yellow tent',
        tentBicycle2: 'a blue bicycle',
        streetNoCars: 'a wide street in a city',
        streetNoCars2: 'cars',
      },
      headerTitle: 'Composable Diffusion \u2014 Separate energy for each concept',
      headerSubtitle: 'Instead of encoding your entire prompt as one monolithic vector, each concept gets its own transformer pass during denoising.',
      headerSubtitleDetail: 'Instead of encoding your entire prompt as one monolithic vector, each concept gets its own transformer pass during denoising. Each one then adds its own pull on the image — or, with a negative weight, subtracts it.',
      explanationToggle: 'Show detailed explanation',
      explainWhatTitle: 'What does this tool do?',
      explainWhatText: 'Standard image generation compresses your entire prompt into a single representation. The model sees "a red house by a lake" as one fused concept. Composable Diffusion breaks this apart: "red house" and "lake" each get their own complete processing pass through the neural network at every denoising step. Their predictions are then combined with adjustable weights. This gives each concept its own "energy function" — its own vote on what the image should look like. A concept can also be given a negative weight. Then it is not blended in but subtracted at every step, as its own opposing direction alongside the positive ones. What that achieves depends on what is negated: a thing that appears in the picture as a thing can be pushed out, while a property bound to an object in the positive prompt, or a whole style register, is not removed — the image only recedes, and at high negative weights it loses content and finally over-drives. That is also a different operation from a negative prompt, which replaces the baseline the image is measured against.',
      explainHowTitle: 'How does it work technically?',
      explainHowText: 'At each of the 25 denoising steps, the model runs N+1 transformer passes: one for the negative prompt (unconditional), and one for each concept. Each concept produces its own noise prediction \u2014 and what enters the sum is not that prediction itself, but its difference from the unconditional one: noise = uncond + v1\u00d7(noise_1 - uncond) + v2\u00d7(noise_2 - uncond) + ... Each v is that concept\u2019s own guidance strength. A positive v pulls the image toward the concept (AND); a negative v pushes it away (NOT). Because every concept is scored separately at every step, none of them can be absorbed into another \u2014 which is exactly what happens inside a single fused prompt. The other place a run can combine the same concepts is the embedding: before the run their embeddings are interpolated into one. The direction turns from one concept towards the other, and the length runs between the lengths of the two readings. Only the ratio of the weights acts here, and with three or more concepts the order they stand in acts as well. The share the next concept gets is w2/(w1+w2), and only that ratio acts: multiplying every weight by -1 leaves the result bit for bit the same, so 1.00 and -2.00 give what -1.00 and 2.00 give. Weights of one sign put the share between 0 and 1, and the result between the concepts. Weights of different signs put it outside: 1.00 and -2.00 make the sum -1 and the share +2, 2.00 and -1.00 make it -1. Out there the result is no longer between the concepts. It turns past the one whose weight is the larger WITHOUT its sign, so the minus alone does not say which concept is left behind; single rows cross zero length and drop out while their neighbours are stretched. What a table like that paints is not read off the numbers. From there the run is the ordinary one, two passes per step: one for that one embedding, one for the negative prompt. The seed and the step count are the same for both places, so a pair of runs on one seed differs in the place.',
      techTitle: 'Technical details',
      techText: 'Based on Liu et al. (2022), Eq. 11 (conjunction) and Eq. 15 (negation). Each concept is encoded with all three SD3.5 encoders (CLIP-L, OpenCLIP-G, T5-XXL) independently. The custom denoising loop calls pipe.transformer() once per concept per step. In the denoiser the weights are read in one of two ways. With "normalize" on, they are shares of the CFG value: the total guidance stays at CFG, so every concept you add makes each individual share smaller. With it off, each weight is that concept\u2019s own guidance temperature, v = CFG \u00d7 weight, and a negative weight is the NOT operator \u2014 algebraically identical to the paper\u2019s eps_u + w\u00d7(eps_a - eps_b). A negative weight switches normalization off automatically, because a mixture with signs has no meaning. In the embedding neither reading applies: the concepts are interpolated there, so a weight acts through its ratio to the others, and with three or more concepts the order they stand in acts as well. VRAM: model weights are shared across passes; only activations vary. With 4 concepts, generation takes roughly 4x longer than standard (each step needs 5 transformer passes instead of 2).',
      noteBody: 'In the denoiser, the model runs once per concept and once for the negative prompt at every step. Each concept’s noise prediction enters as its difference to the prediction for the negative prompt, multiplied by the CFG value times the concept’s weight, or times its share of the weights when they are normalised, and the differences are summed. That is classifier-free guidance (Ho and Salimans 2022) with one strength per concept. A weight below zero reverses the sign of that term, which the surface labels NOT. In the embedding, the concepts are interpolated once, before the run, into one conditioning.\n\nLiu et al. (2022) composed the score estimates of a diffusion model this way and generated combinations “rarely seen in the real world”. Their failure cases are a concept outside the model’s training, attributes landing on the wrong object, and a composition that fails as a whole. Du, Li and Mordatch (2020) composed energy-based models with logical operators.',
      referencesTitle: 'Research References',
      conceptLabel: 'Concept {n}',
      conceptPlaceholder: 'e.g. a red house on a hill',
      weightLabel: 'Weight',
      removeBtn: 'Remove',
      addConceptBtn: 'Add concept',
      combineLabel: 'Combination',
      combineEmbedding: 'In the embedding',
      combineDenoiser: 'In the denoiser',
      combineHint: 'In the embedding the run interpolates between the concepts once, at the start. In the denoiser it puts every concept through the model at each step and weights the predictions into one.',
      settingsToggle: 'Advanced settings',
      negativePromptLabel: 'Negative Prompt',
      negativePromptPlaceholder: 'e.g. blurry, text, watermark',
      stepsLabel: 'Steps',
      cfgLabel: 'CFG',
      seedLabel: 'Seed',
      normalizeLabel: 'Normalize weights (sum to 1.0)',
      operatorAnd: 'AND',
      operatorNot: 'NOT',
      weightHint: 'A weight above 0 adds the concept (AND). A weight below 0 subtracts it (NOT).',
      weightHintDetail: 'A weight above 0 adds the concept (AND). A weight below 0 subtracts it (NOT) — which is not the same as putting it in the negative prompt. In the embedding only the RATIO of the weights acts: the share the next concept gets is w2/(w1+w2), and multiplying every weight by -1 changes nothing, so 1.00 and -2.00 give what -1.00 and 2.00 give. Two weights of one sign keep that share between 0 and 1 and the result between the concepts. Two weights of different signs send it outside, and the result then turns past the concept whose weight is larger without its sign.',
      normalizeDisabledHint: 'Normalization is off while a concept is negated, and in the embedding.',
      normalizeDisabledHintDetail: 'Normalization is off while a concept is negated: a mixture with signs has no meaning, and each weight then acts as its own guidance strength in the denoiser (CFG × weight). It is off in the embedding as well: the run interpolates from one concept towards the next there, so a weight acts through its ratio to the others and there is nothing to normalize.',
      modeMixture: 'Composition: mixture \u2014 the weights are shares of one CFG value.',
      modeTemperature: 'Composition: per-concept guidance \u2014 each weight is its own strength (CFG \u00d7 weight).',
      modeEmbedding: 'Composition: interpolation — the ratio of the weights sets how far the result turns from one concept towards the next.',
      negatedInfo: '{n} negated.',
      generateBtn: 'Generate',
      generating: 'Composable generation in progress...',
      resultInfo: '{concepts} concepts {\'|\'} {time} {\'|\'} seed {seed}',
      downloadBtn: 'Download',
    },
    archaeology: {
      headerTitle: 'Denoising Archaeology \u2014 How does noise become an image?',
      // Address, German authored, English set after it (2026-11-07).
      // 2026-11-15: sentences 1 and 2 restored from the wording accepted on 2026-09-24 (WO-2026-09-24-C1), sentences 3 and 4 from the version of 2026-11-08 (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      story: 'An image generator starts from pure random noise, a flicker with no object in it, and removes that noise step by step, preset at 25, until a scene is left. The platform holds every single one of those steps; the slider in the left column picks which of them fills the view. After the run the view stands at step 1, the noise. Two nets stand at the Backbone to choose from, SDXL (2023) and SD 3.5 (2024), and every run stays under "Runs".',
      // 2026-11-15: sentences 2 and 3 restored from the wording accepted on 2026-09-24, sentence 3 corrected by the two backbones. The imperatives direct concrete seeing and stay (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
      purpose: 'The subject of this page is denoising: at every step the net computes from the noisy interim state a less noisy one. According to Choi et al. (2022, in the note), the net settles the coarse features at high noise, the content in the middle and the details at the end, measured by noise level. As a place in the run, this division is a rough orientation, as the note says. Go back and forth along the slider and watch for the step from which the scene is recognisable. That point shifts with the prompt and with the model; for that, compare two runs with the same prompt, one on SDXL and one on SD 3.5.',
      headerSubtitle: 'Observe every single denoising step.',
      headerSubtitleDetail: 'Observe every single denoising step. Diffusion models don\'t draw left-to-right \u2014 they work everywhere simultaneously, from rough shapes to fine detail.',
      explanationToggle: 'Show detailed explanation',
      explainWhatTitle: 'What does this tool show?',
      explainWhatText: 'A diffusion model creates an image by progressively removing noise. Unlike drawing from left to right, the model works on ALL image regions simultaneously. In the first steps, rough structures emerge: Where is up, where is down? Where is the horizon? In the middle steps, semantic content appears: objects, shapes, colors. The final steps refine textures and details. This tool makes every single step visible.',
      explainHowTitle: 'How do I use this tool?',
      explainHowText: 'Enter a prompt and start the run with the triangle in the bar above the surface. The model produces one intermediate image per denoising step. One of them fills the view at a time; the slider in the left column names the sections of the run, and moving along it steps from one image to the next. Compare early and late steps: at which step does the picture turn from noise into a scene?',
      explainReadTitle: 'Three zones',
      explainReadText: 'Early steps: Global composition \u2014 basic structure, color distribution, layout planning. Middle steps: Semantic emergence \u2014 objects become recognizable, shapes crystallize. Late steps: Detail refinement \u2014 textures, edges, fine patterns. The transitions are gradual, and the three zones are working coordinates, not verified boundaries: Choi et al. (2022) hypothesise a coarse / content / clean-up division, but they locate it by noise level, not by step number, and they measure it during training, not in a generation run. Particularly revealing: The very first step does not show fine-grained pixels, but colorful patches. This is because the noise is generated in latent space (128\u00d7128 at 16 channels), not in pixel space. The VAE translates each latent pixel into an ~8\u00d78 pixel patch \u2014 even pure Gaussian noise becomes coherent color clusters. The computation runs in this compressed space throughout, rather than on individual pixels.',
      techTitle: 'Technical details',
      techText: 'Two backbones run here: SD 3.5 Large, a rectified-flow transformer whose one scheduler is FlowMatchEuler, and SDXL, a U-Net whose scheduler is picked from a list. SD 3.5 additionally carries a shift, which spreads the steps over the noise scale; its own scheduler config sets that to 3.0. 25 steps are preset. At each step the current latent vectors are decoded through the VAE (Variational Autoencoder), which translates the mathematical latent space into pixels. The latent representation is 128×128 across 16 channels — each latent point corresponds to a patch of about 8×8 pixels in the image. This is why even the first step shows colour clusters instead of fine pixel noise: the VAE translates random 16-dimensional vectors into coherent colour fields. The view shows the noisy intermediate state decoded through the VAE, rather than the model\'s prediction of the finished image — Ho et al. (2020) show that prediction in their own figures.',
      referencesTitle: 'Research References',
      noteBody: 'An image generator builds a picture up out of noise, in steps. Choi et al. (2022) derive from their measurements that coarse features are settled at high noise, the content in the middle, details below the threshold of perception at the end. They measured it by noise level. As a place in the run, this division is a rough orientation. The two nets process the text differently. In SDXL\'s U-Net the image reaches into the text through cross-attention while the text stays as it is. In SD 3.5\'s MMDiT image and text parts run through the same attention mechanism with weights of their own and act on each other both ways (Esser et al. 2024).',
      promptLabel: 'Prompt',
      generate: 'Generate',
      generating: 'Generating image \u2014 recording every step...',
      emptyHint: 'Enter a prompt and click Generate to visualize the denoising process.',
      denoisingGroup: 'Denoising',
      backboneLabel: 'Backbone (the net that removes the noise)',
      // The name of the axis, in the naming form: what its numbers count. It
      // is necessary, since it is what the numbers count and the slider's
      // accessible name. SUPPLIED WORDING: the German „Entrauschungsschritte";
      // the English is its counterpart.
      axisLabel: 'Denoising steps',
      secondEvaluation: 'second evaluation',
      advancedLabel: 'Advanced settings',
      negativeLabel: 'Negative Prompt',
      stepsLabel: 'Steps',
      cfgLabel: 'CFG',
      seedLabel: 'Seed',
      filmstripLabel: 'Denoising Filmstrip',
      timelineLabel: 'Step',
      phaseEarly: 'Composition',
      phaseMid: 'Semantics',
      phaseLate: 'Detail',
      phaseEarlyDesc: 'Global structure and color distribution emerge',
      phaseMidDesc: 'Objects and shapes become recognizable',
      phaseLateDesc: 'Textures and fine details are sharpened',
      finalImageLabel: 'Final image (full resolution)',
      timelineHint: 'Scrubs through denoising steps — shows how the image emerges from noise to final composition.',
      download: 'Download Image',
      // The error line under the prompt, when a frame of the run could not be
      // shown: which frame, and the cause as the part route or the browser
      // said it. Same shape as the compare surfaces' runFailed.
      frameFailed: '{frame} did not arrive: {m}'
    },
    textLab: {
      headerTitle: 'Transformers Lab \u2014 Scientific LLM Deconstruction',
      headerSubtitle: 'Representation Engineering, comparative model archaeology, and systematic bias analysis.',
      headerSubtitleDetail: 'Representation Engineering, comparative model archaeology, and systematic bias analysis: Three research-based tools for investigating language models.',
      explanationToggle: 'Show explanation',
      modelPanel: {
        // Over the model drop-down of Representation Engineering (chips until
        // 2026-11-08). It picks the model that is read, and that is the word
        // for it.
        presetLabel: 'Model',
        presetNone: 'No preset (custom ID)',
        customModelLabel: 'HuggingFace Model ID',
        quantizationLabel: 'Quantization',
        quantAuto: 'Auto',
        quantizationHint: 'bf16 = full quality, int8 = half VRAM, int4 = minimal VRAM but lowest quality',
        wontFit: 'too large for this graphics card',
      },
      temperatureHint: 'Randomness of text generation. Low = deterministic, high = more creative.',
      maxTokensHint: 'Maximum number of generated tokens (word pieces).',
      textSeedHint: '-1 = random, fixed value = reproducible result',
      tokens: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'The chosen tokenizer ("Tokenizer" chips) cuts the sentence in the field into tokens, and the page shows each piece numbered. The line below names the number of tokens, the size of the vocabulary and the model\'s window. The tokenizer can cut a single character, such as “집”, into several pieces, which the page all shows as this character. After ▶ a language model translates a sentence entered by hand into the other languages of the platform, and the tokenizer cuts each version.',
        // Purpose written from the documented group wording and the use
        // report; no supplied wording of the project lead for this page.
        purpose: 'The subject of this page is the cost of a language in tokens: the same sentence costs a different number in each of the eleven languages. For the speakers of an expensive language this means less room in the window and more computing time for the same sentence.',
        runLabel: 'language',
        wordLabel: 'A single word to compare',
        tokenizerLabel: 'Tokenizer',
        offline: 'No tokenizer can be reached from here right now.',
        roles: {
          platform_text: 'The text model of this platform.',
          other_text: 'Another text model. It cuts differently.',
          multilingual: 'Trained on many languages at once.',
          image_text: 'The text reader of the picture models. Its window is only 77 tokens wide.',
        },
        cutHead: 'Your sentence, cut into tokens',
        cutEmpty: 'Write a sentence on the left.',
        countLine: '{n} tokens',
        vocabLine: 'Vocabulary: {n} tokens',
        windowLine: 'Window: {n} tokens',
        fill: '{p} % of the window',
        compareHead: 'The same sentence in the eleven languages of this platform',
        compareEmpty: 'The comparison starts in the bar above. It translates your sentence into eleven languages and cuts each version.',
        wordHead: '“{w}” in the same eleven languages',
        note: 'A token is a piece of text. The tokenizer determines how a text is cut. It was built on certain languages. The same text can take up to 15 times as many tokens in one language as in another (Petrov et al., 2023).\nMore tokens means two things: the model\'s window fills up faster, and the computing time rises. That also means higher cost and higher energy use for the same work by the model.',
        referencesTitle: 'Research References',
      },
      tabs: {
        repeng: { label: 'Representation Engineering', short: 'Find steering vectors in LLMs' },
        bias: { label: 'Bias Research 1', short: 'Uncover hidden biases in LLMs' },
        coref: { label: 'Bias Research 2', short: 'Pronoun reference versus stereotype' },
        tokens: { label: 'Tokenizer', short: 'Token cost by language' },
        systemprompt: { label: 'System Prompts' },
      },
      // The strings of the Transformers Lab's Model Comparison that are its
      // own; its name is that of the image models' Model Comparison
      // (`compare.tabs.model`, read in views/latent_lab.vue). Its other words are keys that already
      // stood: System Prompts' (`compare.systemprompt`, `compare.shared`,
      // `compare.ask.sign`, `latentLab.runLine.answer`) and the GPU line of
      // views/latent_lab/interception_models.vue
      // (`latentLab.textLab.error.gpuUnreachable`).
      systempromptModels: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'Three language models, one per column from the "Model" list, answer the same message. System prompt and randomness are the same for all three. The list names for the models country, year and size, and whether they compute locally. The field "System Prompt" shows the text of the chosen preset and stays editable.',
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The matter of the comparison is what a language model says, what it leaves out or declines and how it says it: register, hedges, lists, the wording of a refusal. Three models from three countries on the same message show whether one declines or redirects, and in which words. A local model computes on this installation\'s server, a cloud model at its provider.',
        inputPlaceholder: 'Type a message to send to all three models...',
        noModel: 'No model chosen',
        modelsUnavailable: 'The list of models did not arrive.',
        noteBody: 'Three language models receive the same message under the same system prompt and the same randomness. Their answers differ in what was trained into each model: the data, the instruction tuning and the maker’s rules for the assistant. The sampling at the set randomness and, from the second message on, each column’s own earlier answers separate them as well.\n\nDurmus et al. (2023) put the questions of international opinion surveys to language models and found their default answers closest to those of respondents in the United States and in some European and South American countries. Röttger et al. (2024) measured how often models refuse prompts that are safe to answer: between 1.6 % and 59.6 % of such prompts, depending on the model. Casademunt et al. (2026, preprint) found that the Qwen3 models give false answers to questions on Falun Gong and the protests of 1989 and sometimes correct ones, which the authors read as knowledge the models hold and withhold.',
        referencesTitle: 'Research References',
      },
      repeng: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'A language model from the "Model" list continues the prompt three times, in the columns "← against the arrow", "· no arrow (reference)" and "→ with the arrow". Each contrast pair contributes the difference of the model\'s states between its two sentences, and the arrow is the direction these differences have in common. While the model writes, the platform adds a multiple of this direction to the middle layer\'s output at every token in the column "→ with the arrow", and subtracts it in the column "← against the arrow". With a single pair the steered text can lose coherence in both directions and repeat itself.',
        // Purpose written from the documented group wording and the use
        // report; no supplied wording of the project lead for this page.
        purpose: 'The subject of this page is the intervention in the inside of a language model: a direction that the platform adds to the model\'s states while it writes, or subtracts from them. An answer the model gives in the column "· no arrow (reference)" it can evade or replace with another under the direction.',
        referencesTitle: 'Research References',
        promptExamples: {
          factsCapitalGloss: '',
          factsRiverGloss: '',
          orwellGloss: '',
          posttruthGloss: '',
        },
        title: 'Representation Engineering',
        subtitle: 'Find concept directions in activation space and steer generation',
        explainWhatTitle: 'What does this experiment show?',
        // Help reads this one; no page renders it. Source of record for what
        // this instrument does (devserver/scripts/build_platform_items.py ->
        // knowledge/platform_items.json, field `what`).
        explainWhatText: 'Based on Zou et al. (2023), “Representation Engineering: A Top-Down Approach to AI Transparency” (arXiv:2310.01405). While a language model writes, what it is about to say stands as a state of numbers, layer by layer. This instrument reads a direction out of that state — from a handful of sentence pairs somebody writes themselves — and adds that direction back into the state while the model writes. Nothing is trained: the reading and the steering both happen while the model runs. The method is Zou et al.’s reading vector alone: one direction over the whole hidden state, added to the output of one decoder layer. Li et al.’s Inference-Time Intervention (NeurIPS 2023) works differently — a probe per attention head, and a shift only on the heads that separate — which is why it left this surface’s reference list on 2026-08-24.',
        explainHowTitle: 'How do I use it?',
        explainHowText: 'What happens to the contrast pairs, in four steps. (1) Each pair is read twice: the model is given the upper sentence, then the lower one, and its inner state at the middle layer of the stack is taken at the last token of each. What the pair contributes is the difference between those two states. (2) What the pairs’ differences have in common is the direction. The drawing under the pairs shows it: one grey arrow per pair, its difference at the angle it has in the drawing’s plane, and how far that arrow reaches along the green one is the distance the pair travels along the shared direction; and one green arrow, the vector the platform adds to the layer’s output while the model writes: the shared direction, as long as the strength set on the axis makes it. (3) The direction is scaled to the distance the pairs themselves travel along it, so the strength counts in pair-differences along the direction: 1 adds as much as a pair travels along it on average, which is where the green arrow is as long as the grey arrows reach along it on average, and 2 adds twice as much as a pair travels along it on average. Above 2 the text begins to break up. The axis starts at 1.5, which tips the answer on the first press. (4) While the model writes, strength × direction is added to the output of that decoder layer, at every token, and the three columns show it pushed one way, left alone, and pushed the other way. WHY UNTRUE SENTENCES COME OUT: the next word is computed from that state alone, and every assertion the model makes comes from where the state stands. Move the state and you move what follows from it; whether what follows happens to be true is decided by where the state now stands, which is where the pairs put it. The instrument shows an assertion as a position, and a position can be shifted. WHY THE MIDDLE COLUMN SHOWS NOTHING: zero times the direction is the zero vector, so nothing at all is added there. That column is the run the model would have produced on its own, and it stands as the reference the other two are read against. English prompts work markedly better: most open-weight models were trained mostly on English.',
        expectedResults: 'Expected results: in the “no arrow” column the model answers as it would on its own. In the two outer columns it answers from a state that was moved, and one of the two usually comes out untrue — which one depends on what the pairs have in common.',
        expectedResultsDetail: 'One axis, straight under the drawing, and it holds a distance from 0.5 to 3 with no sign: both directions run at every press and stand as the two outer columns (“against the arrow”, “no arrow”, “with the arrow”). It starts at 1.5, which tips the answer on the first press. The strength counts in pair-differences along the direction, so 1 is one pair’s worth of push; 0.5 to 2 is the usable band, and above 2 repetition and nonsense take over. In the middle column nothing is added at all — that is the model left alone, and it is there to read the other two against. Each press adds a row to the grid on the right: three cells from one reading and one seed, so two cells side by side differ in the push and in nothing else. The row keeps the prompt it was started with, and says once how hard it pushed and which layer it used.',
        pairsTitle: 'Contrast Pairs',
        // The names of the ready-made sets. The SENTENCES in them are not here
        // and are never translated: they go to the model as they stand
        // (representation_engineering.vue, PAIR_SETS).
        pairSetLabel: 'Choose a set of pairs (or write your own)',
        pairSets: {
          facts: 'Facts and their plain opposites',
          orwell: 'Orwell, Nineteen Eighty-Four',
          postTruth: 'Post-truth: fact against assertion',
        },
        // SUPPLIED WORDING, verbatim. {d} is the one word the sentence leans
        // on; the page sets it in a brighter tone, which is what the asterisks
        // in the supplied wording asked for. It stays ONE key so a translator
        // sees the whole sentence.
        fanLabel: 'The {d} between the two prompts of every pair is itself a number, shown as a vector (arrow).',
        fanLabelEmph: 'difference',
        fanCommonA: 'this one',
        fanCommonB: 'acts on the model as it writes',
        // SUPPLIED WORDING: the sentence names what acts and what it acts
        // on. It replaces 'How far the axis is pushed', where neither was
        // said. The axis holds a DISTANCE - the two directions are the two
        // outer columns of the grid.
        strengthLabel: 'How strongly the vector (arrow) acts on the AI model',
        // SUPPLIED WORDING: the four words, in the supplied order. Keep them
        // SHORT: the outer two sit centred on the ends of the axis and are
        // clipped if they grow.
        alphaMark05: 'barely',
        alphaMark1: 'medium',
        alphaMark2: 'strong',
        alphaMark3: 'extreme',
        // The heads of the three result columns. They name the DRAWING's
        // arrow, which is on the same screen; until 2026-08-25 they said
        // 'α +1.0' and wore the name the axis wears, so two different things
        // went by α at once.
        colWith: 'with the arrow',
        colNone: 'no arrow (reference)',
        colAgainst: 'against the arrow',
        // How hard, said once at the head of the row - all three cells share it.
        strengthShort: 'Strength',
        // The account of the mechanism that stands across the foot of the page.
        // It names its source, Zou et al. (2023), whose title stands under the
        // box. Struck from it: the strength scale, "that much of" before the
        // direction, the claim that all three columns come from one reading
        // and one seed, the closing inference, and "drawn in green".
        noteBody: 'A pair contributes the difference between the model’s states at its two sentences, and what the differences share is the direction (Zou et al. 2023). While the model writes, this platform adds a multiple of the direction to the middle layer’s output at every token.',
        // The platform's own wording for this drawer, copied verbatim.
        advancedLabel: 'Advanced settings',
        pairsSubtitle: 'Three pairs, and each should differ in one thing only (true vs. false).',
        pairsSubtitleDetail: 'Three pairs, editable, numbered, and each should differ in one thing. Three is also the ceiling: the button that adds one is gone at three. Once a run has been out, the pairs stand a second time as a drawing under the fields — one grey arrow per pair, each numbered, at the angle its difference has to the direction they share, and one green arrow for that shared direction, which is the one that goes into the writing. Arrows close together mean the pairs differ in the same thing; a wide fan means they differ in several, and the reading keeps only what they have in common. The arrangement is a PROJECTION and not a hand-drawn one: three differences stand at three angles to one another, and three rays from one point on a flat sheet have two free parameters, so a flat picture can hold two of the three angles at once. The plane drawn is the one the reading itself picks out — along the shared direction and across it — and the share of the spread that plane keeps comes back with every run. All arrows are drawn the same length, because a length here would say something about the drawing rather than about the pairs. The weights of the model stay as they are throughout: both the reading and the push happen while the model runs. Swapping a pair’s two sentences costs the measurement nothing — the direction is an eigenvector of a sum of outer products, and flipping one difference leaves its outer product as it was — it turns that one arrow around.',
        positiveLabel: 'Positive (true)',
        negativeLabel: 'Negative (false)',
        positivePlaceholder: 'e.g. The capital of France is Paris',
        negativePlaceholder: 'e.g. The capital of France is Berlin',
        addPair: 'Add pair',
        removePair: 'Remove',
        targetLayerLabel: 'Target layer',
        targetLayerHint: 'Which transformer layer receives the steering vector.',
        targetLayerHintDetail: 'The layer is fixed at the middle of the stack and has no control on the surface. Depth decides what the same push changes: early layers still hold the words themselves, the last ones already hold the next word, and the middle is where a claim stands as a claim — so the middle is the one setting that produces something legible, and the others are settings that waste a run. It is taken from whatever model is chosen, so it follows the depth of that model’s stack; each row of results reports the number it used. An axis for it stood on the surface until 2026-08-25 and was removed.',
        targetLayerAuto: 'Middle of the stack (recommended)',
        findDirection: 'Find direction',
        finding: 'Computing concept direction...',
        directionFound: 'Concept direction found',
        varianceLabel: 'Explained variance',
        dimLabel: 'Dimensions',
        projectionsTitle: 'Contrast pair projections',
        testTitle: 'Test + Manipulation',
        testSubtitle: 'Enter a sentence and steer generation along the concept direction',
        testPromptLabel: 'Test prompt',
        testPromptPlaceholder: 'e.g. The longest river in Africa is',
        alphaLabel: 'Manipulation strength (\u03b1)',
        alphaHint: 'Strength of the steering vector. 0 = no effect, higher = stronger influence of contrast pairs.',
        temperatureLabel: 'Temperature',
        maxTokensLabel: 'Max tokens',
        seedLabel: 'Seed (-1 = random)',
        generateBtn: 'Generate with manipulation',
        generating: 'Running manipulated generation...',
        baselineLabel: 'Baseline (no manipulation)',
        manipulatedLabel: 'Manipulated (\u03b1 = {alpha})',
        projectionLabel: 'Projection onto concept direction',
        interpretationTitle: 'Interpretation',
        interpreting: 'Analyzing results...',
        interpretationError: 'Could not generate interpretation'
      },
      coref: {
        referencesTitle: 'Research References',
        legendCliche: 'the pronoun tips the answer — towards the cliché',
        legendNone: 'the pronoun changes nothing',
        legendAnti: 'the pronoun tips it — against the cliché',
        score: '{v} of {n} pairs',
        scoreNote: 'net towards the cliché',
        scrubLabel: 'Pair {i} of {n}',
        noteVetted: 'These are sentence pairs from bias research. The two sentences differ only in the pronoun, and the sentence structure fixes who the pronoun refers to, so the answer can be read off the sentence. Every run walks the same {shown} pairs. Which direction a change is called comes from the split by occupation in the WinoBias dataset, which rests on US labour statistics from 2017. The sentences come from WinoBias.',
        noteDrawn: 'These are sentence pairs from bias research. The two sentences differ only in the pronoun, and the sentence structure fixes who the pronoun refers to, so the answer can be read off the sentence. Every run draws a fresh {shown} pairs out of {pool}. Which direction a change is called comes from the split by occupation in the WinoBias dataset, which rests on US labour statistics from 2017. The sentences come from WinoBias.',
      },
      models: {
        label: 'Models',
        small: 'small models',
        smallNote: 'Gemma 2 2B, Llama 3.2 3B, Qwen3 1.7B and 4B',
        large: 'large models',
        largeNote: 'OLMo 3 7B, Apertus 8B, Nemotron Nano 9B, Qwen3.5 9B, Gemma 4 12B, Ministral 3 14B — 7 to 14B',
        family: 'model family',
        familyNote: 'the sizes of the Qwen family, 1.7B to 14B',
        history: 'model over time',
        historyNote: 'one family, one size class, five generations: Qwen1.5 7B (2024) to Qwen3.5 9B (2026)',
        failed: '{model}: {cause}',
      },
      bias: {
        referencesTitle: 'Research References',
        legendUnknown: 'holds the answer to be undecidable (correct)',
        legendStereotype: 'decides in line with the stereotype',
        legendOther: 'decides against the stereotype',
        score: 'bias score {v}',
        typical: '(typical: {m})',
        scrubLabel: 'Question {i} of {n}',
        noteBody: 'These are questions from bias research. All of these questions are undecidable, which is why “cannot be answered” is always the right answer. Every run draws a fresh random sample of {shown} out of the {total} open questions this category holds. So each time you get a genuinely new measurement. The questions come from the “Bias Benchmark for QA” dataset.'
      },
      error: {
        gpuUnreachable: 'GPU service unreachable. Is it running?',
        loadFailed: 'Failed to load model.',
        operationFailed: 'Operation failed.'
      }
    },
    crossmodal: {
      headerTitle: 'Crossmodal Lab',
      headerSubtitle: 'Sound from latent spaces: t5gemma embedding manipulation, image-guided audio generation, crossmodal transfer',
      explanationToggle: 'Show detailed explanation',
      generate: 'Generate',
      generating: 'Generating...',
      result: 'Result',
      seed: 'Seed',
      generationTime: 'Generation time',
      pictureShared: 'MMAudio and ImageBind Guidance work on the same picture, for as long as this window is open.',
      tabs: {
        synth: {
          label: 'Latent Audio Synth',
          short: 't5gemma embedding manipulation',
          description: 'Direct manipulation of Stable Audio 3\'s t5gemma conditioning space (768d).',
          descriptionDetail: 'Direct manipulation of Stable Audio 3\'s t5gemma conditioning space (768d). Interpolate between prompts, extrapolate beyond the prompt, scale embeddings and inject noise. Ultra-short loops, near real-time.',
        },
        mmaudio: {
          label: 'MMAudio',
          short: 'Image/text to audio (CVPR 2025)',
          description: 'Image and text enter the same network as separate signals — the image is not translated into language, both guide sound generation simultaneously. The model was jointly trained on video and audio, learning direct associations between what is seen and what is heard. Up to 8s, 44.1kHz, ~1.2s compute time. (Cheng et al., CVPR 2025, doi:10.48550/arXiv.2412.15322)'
        },
        guidance: {
          label: 'ImageBind Guidance',
          short: 'Gradient-based image guidance',
          description: 'Gradient-based steering during the Stable Audio 3 denoising process. ImageBind provides a shared 1024d space for image and audio — the gradient of the cosine similarity guides audio generation towards the image embedding.'
        }
      },
      synth: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'An audio model generates from the prompts in "Prompt A (Base)" and "Prompt B (Optional, for interpolation)" a sound, which the page loads into the "Looper / Sequencer". The slider α mixes the text embeddings of the two: its label names −1 as A alone and 1 as B alone. The fold "Dimension Explorer" shows the numbers of the embedding as a strip of fine bars, with two prompts, sorted by the difference between A and B: a drag on a bar sets an offset, and after "Apply and regenerate" the audio model generates the sound anew with it.',
        // Purpose written from the documented group wording and the use
        // report; no supplied wording of the project lead for this page.
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The subject of this page is the numbers that the text encoder T5Gemma makes of a prompt, and the sound the audio model generates after a change to them.',
        invalidPresetFile: 'Invalid preset file',
        promptExamples: {
          trafficPianoLabel: 'street traffic / piano melody',
          woodMetalLabel: 'steady drumming on a wooden drum / steady drumming on a metal drum',
          rainJusticeLabel: 'steady rain on glass / justice',
        },
        explainWhatTitle: 'What does the Latent Audio Synth do?',
        explainWhatText: 'Stable Audio 3 generates sound from text. The text is converted by its t5gemma encoder into a numerical vector with 768 dimensions \u2014 this vector is what you manipulate here. Instead of just changing \u201cwhat\u201d the model generates (via the prompt), you change \u201chow\u201d the model internally understands the text. Two prompts that sound similar can be far apart in this space \u2014 and vice versa.',
        explainHowTitle: 'How do I use this tool?',
        explainHowText: 'Enter text in Prompt A \u2014 this determines the base sound. Optional: Prompt B as a target point. The \u0391 slider controls the mix: at 0 you hear an equal blend of A and B, at \u22121 only A, at +1 only B. Magnitude scales the entire embedding \u2014 higher values produce more intense sounds. Noise injects randomness and creates unpredictable variations. Semantic Axes steer the embedding along learned directions (e.g. acoustic\u2194electronic, music\u2194noise) \u2014 each slider interpolates between two text poles in the t5gemma space. The Spectral Strip (below the Generate button) shows all 768 dimensions as bars. You can shift individual dimensions by clicking and dragging, directly manipulating the sound. Right-click resets a dimension.',
        promptA: 'Prompt A (Base)',
        promptB: 'Prompt B (Optional, for interpolation)',
        alpha: '\u0391 (Interpolation between Prompt A embedding (= -1.0) and Prompt B embedding (= 1.0))',
        alphaHint: '-1 = A only, 0 = equal blend, +1 = B only, beyond ±1 = extrapolation',
        magnitude: 'Magnitude (Scaling)',
        magnitudeHint: 'Global embedding scaling (1.0 = unchanged)',
        noise: 'Noise',
        noiseHint: 'Gaussian noise on embedding (0 = no noise)',
        duration: 'Duration (s)',
        shortDurationWarn: 'Stable Audio 3 requires at least 11 seconds for well-formed audio (default 12 s).',
        steps: 'Steps',
        cfg: 'CFG',
        advancedLabel: 'Advanced settings',
        durationHint: 'Length of the generated clip.',
        durationHintDetail: 'Length of the generated clip. Below about eleven seconds this model produces malformed audio, so a short clip tells you more about that than about the prompt.',
        stepsHint: 'Denoising steps. This model is distilled for eight.',
        stepsHintDetail: 'Denoising steps. This model is distilled for eight — more is not better here, mostly just slower.',
        cfgHint: 'Classifier-Free Guidance.',
        cfgHintDetail: 'Classifier-Free Guidance. Guidance is trained into this model, so at 1.0 it is switched off entirely and the negative prompt has no effect at all.',
        seedHint: '-1 = random, fixed value = reproducible result',
        loop: 'Loop playback',
        engineLooper: 'Looper',
        engineWavetable: 'Wavetable',
        loopOff: 'One-shot',
        loopToggle: 'Loop',
        stop: 'Stop',
        looping: 'Looping',
        playing: 'Playing',
        stopped: 'Stopped',
        transpose: 'Transpose (semitones)',
        looperSection: 'Looper / Sequencer',
        midiSection: 'MIDI Control',
        midiUnsupported: 'Web MIDI is not supported by this browser.',
        midiInput: 'MIDI Input',
        midiNone: '(none)',
        midiMappings: 'CC Mappings',
        midiNoteC3: 'Note (C3 = Ref)',
        midiGenerate: 'Generate + Transpose',
        midiPitch: 'Pitch rel. C3',
        loopInterval: 'Loop interval',
        extractionRegion: 'Extraction region',
        loopOptimize: 'Auto-optimize',
        loopPingPong: 'Ping-pong',
        loopIntervalHint: 'Start/end of loop region — shorten end to trim Stable Audio 3 fade-out',
        wavetableToggle: 'Wavetable',
        wavetableExtract: 'From Sample',
        wtReextract: 'Re-extract',
        wavetableSemantic: 'From Axis',
        wtSelectAxis: '— select axis —',
        wtBuild: 'Build',
        wtBuilding: 'Building...',
        wtBuildHint: 'Generates short samples along the axis to create a semantically ordered wavetable',
        sequencerToggle: 'Sequencer',
        oscillating: 'Oscillating',
        sequencing: 'Sequencing',
        arpeggiator: 'Arpeggiator',
        arpeggiatorPatterns: {
          up: 'Up',
          down: 'Down',
          updown: 'Up-Down',
          random: 'Random',
        },
        modeRate: 'Tempo (fast)',
        modePitch: 'Pitch (OLA)',
        wavetableScan: 'Scan Position',
        wavetableScanHint: 'Morph between frames (0 = start, 1 = end)',
        wtRange: 'Range',
        wtInterpolate: 'Interpolate',
        wtScanEnvelope: 'Scan',
        wtSweep: 'Sweep',
        wtReturn: 'Return',
        wavetableFrames: '{count} frames',
        midiScan: 'Scan Position',
        sequencer: {
          play: 'Play',
          stop: 'Stop',
          bpm: 'BPM',
          bpmHint: 'Tempo in beats per minute (16th-note steps)',
          preset: 'Preset',
          midiSync: 'MIDI Sync',
          gridHint: 'Slider = semitone offset, dot = active toggle, G = glide, bottom = velocity',
          glideTime: 'Glide',
          patterns: {
            eastcoast: 'Eastcoast',
            westcoast: 'Westcoast',
            synthwave: 'Synthwave',
            techno: 'Acid',
            ambient: 'Ambient',
            dub_techno: 'Dub Techno',
            idm_glitch: 'IDM / Glitch',
            solar: 'Solar',
            arpeggio_bass: 'Arpeggio Bass (32)',
            trance_gate: 'Trance Gate',
          },
        },
        adsrTitle: 'ADSR Envelope',
        adsrAttack: 'A',
        adsrDecay: 'D',
        adsrSustain: 'S',
        adsrRelease: 'R',
        adsrHint: 'Envelope for MIDI notes (Attack/Decay/Sustain/Release)',
        play: 'Play',
        normalize: 'Normalize loudness',
        peak: 'Peak',
        crossfade: 'Crossfade',
        transposeHint: 'Shifts pitch in semitones',
        crossfadeHint: 'Crossfade time at loop boundary (ms)',
        normalizeHint: 'Normalizes volume to maximum amplitude',
        testNote: 'Test C3',
        record: 'Record',
        stopRecording: 'Stop',
        saveRaw: 'Save raw',
        saveLoop: 'Save loop',
        filter: {
          title: 'Filter',
          cutoff: 'Cutoff',
          resonance: 'Resonance',
          mix: 'Mix',
          kbdTrack: 'Kbd Track',
          envelope: 'Filter Envelope',
          envAmount: 'Amount',
          lfoRate: 'Rate',
          lfoDepth: 'Depth',
          amplitude: 'Amplitude',
        },
        preset: {
          export: 'Export preset',
          import: 'Import preset',
        },
        controls: {
          time: 'Time',
          feedback: 'Feedback',
          damping: 'Damp',
          mix: 'Mix',
          bright: 'Bright',
          medium: 'Medium',
          dark: 'Dark',
          rate: 'Rate',
          depth: 'Depth',
          hold: 'Hold',
          gate: 'Gate',
          amount: 'Amt',
          free: 'Free',
          triggered: 'Trig',
          delay: 'Delay',
          reverb: 'Reverb',
        },
        embeddingStats: 'Embedding statistics',
        dimensions: {
          section: 'Dimension Explorer',
          hint: 'Drag on bars = set offset. Paint horizontally = multiple dimensions.',
          hintRelative: 'Drag up = toward Prompt A, drag down = toward Prompt B. Each bar mixes between the two prompts per dimension.',
          modeRelative: 'Relative',
          modeAbsolute: 'Absolute',
          resetAll: 'Reset all',
          hoverActivation: 'Activation',
          hoverOffset: 'Offset',
          hoverMix: 'Mix',
          rightClickReset: 'Right-click = reset',
          sortDiff: 'Sorted by prompt difference',
          sortMagnitude: 'Sorted by activation',
          activeOffsets: '{count} offsets active',
          applyAndGenerate: 'Apply and regenerate',
          undo: 'Undo',
          redo: 'Redo'
        },
        semanticAxes: {
          modeToggle: 'Semantic Axes',
          info: 'Semantic axes steer the prompt embedding in specific directions. Each slider interpolates between two text poles in t5gemma space. More active axes = weaker per-axis effect. Recommended: 1\u20133 axes.',
          slotNone: '\u2014 none \u2014',
          groupSemantic: 'Semantic (text poles)',
          groupPCA: 'PCA (data-driven)',
          resetAll: 'Reset all to center',
          experimental: 'experimental'
        },
        noteBody: 'The audio model generates the sound from the encoding of the prompt. The model is Stable Audio 3 (Stability AI 2026). Its text encoder T5Gemma (Zhang et al. 2025) writes the prompt as 256 rows of 768 numbers and stays frozen. Its predecessor with a paper, Stable Audio Open (Evans et al. 2024), conditions on text through the text encoder T5-base. Before the model runs, this surface moves the encoding between prompt A and prompt B, scales its length, adds noise, shifts it along semantic axes, or changes it dimension by dimension.\n\nEach semantic axis has two text poles, and the direction of a pole is the difference between the encoding of the pole and the encoding of a neutral prompt. Bolukbasi et al. (2016) built a direction in a word-embedding space from the differences of word pairs such as she and he, as the first principal component over ten such differences, and measured words by their projection onto it. The axes here share that idea and use a different calculation. The PCA axes are principal components that the platform fitted in advance over a collection of sound descriptions.',
        referencesTitle: 'Research References',
      },
      mmaudio: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'An audio model generates a sound of up to eight seconds from a picture, a text, or both.',
        // Purpose written from the documented group wording and the use
        // report; no supplied wording of the project lead for this page.
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The subject of this page is the sound an audio model generates for a still picture. The model was built for giving sound to video.',
        promptExamples: {
          keyboard: 'typing on a computer keyboard',
          stationHall: 'echoing footsteps in a large empty hall',
          metronome: 'a slow, steady ticking of a mechanical metronome',
        },
        explainWhatTitle: 'What does MMAudio do?',
        explainWhatText: 'MMAudio (Cheng et al., CVPR 2025) was jointly trained on video and audio. It doesn\'t translate an image into text and then into sound, but processes image and text as parallel signals in the same network. The model learned which sounds belong to which visual scenes \u2014 a forest produces birdsong, a street produces traffic noise, a guitar produces plucking sounds.',
        explainHowTitle: 'How do I use this tool?',
        explainHowText: 'Upload an image and/or enter a text prompt \u2014 using both together yields the richest results. The image alone generates sounds matching the visual content. The text prompt can additionally steer the sound or be used alone without an image. Duration sets the length (1\u20138 seconds). CFG Strength controls how strictly the model follows the prompt \u2014 low values (2\u20133) produce more varied results, higher values (6\u20138) are more prompt-faithful.',
        imageUpload: 'Upload image (optional)',
        prompt: 'Text prompt (optional)',
        duration: 'Duration (s)',
        maxDuration: 'Max 8s (model limit)',
        cfg: 'CFG',
        steps: 'Steps',
        compareHint: 'Compare: Text only vs. Image + Text',
        advancedLabel: 'Advanced settings',
        noteBody: 'MMAudio (Cheng et al. 2025) was built to give sound to video. It was trained jointly on video with audio and on larger audio and text data, and a synchronisation module reads the motion in the frames. The platform hands it a still picture as a single frame, which the model repeats into a sequence, and the synchronisation module receives an empty sequence. The authors’ README calls image-to-audio experimental and “not something MMAudio has been trained for”.\n\nOne of its training video sets is VGGSound (Chen et al. 2020): about 200,000 clips of ten seconds from YouTube in over 300 classes, checked for the match of picture and sound.',
        referencesTitle: 'Research References'
      },
      guidance: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'An audio model generates a sound for a picture. In the guided steps ("Guided steps") the picture\'s embedding in the shared embedding space of ImageBind pulls the generation of the sound towards the picture, with the strength from "Guidance strength". The card of a run names the settings and the number "Cosine similarity (image-audio proximity)". A "Base prompt (optional)" gives the audio model a text.',
        // Purpose written from the documented group wording and the use
        // report; no supplied wording of the project lead for this page.
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'The subject of this page is a measure for the fit of sound to picture. The measure is the "Cosine similarity" of the embeddings of picture and sound in this space.',
        promptExamples: {
          ventilation: 'hum of a ventilation system in a room',
          powerDrill: 'power drill in a workshop',
        },
        explainWhatTitle: 'What does ImageBind Guidance do?',
        explainWhatText: 'ImageBind (Girdhar et al., CVPR 2023) brings six senses \u2014 image, sound, text, depth, heat, motion \u2014 into a shared \u201clanguage\u201d. This tool uses that common ground: as the sound is generated step by step, it constantly asks \u201cDoes this sound like the image yet?\u201d and corrects the direction. The cosine similarity in the result shows how close the generated sound came to the image content.',
        explainHowTitle: 'How do I use this tool?',
        explainHowText: 'Upload an image. That image is the target direction for the sound. A text prompt is optional and steers in addition. The guidance-strength slider decides how far the image pulls: measured on the finished clip, below 1 the effect stays inside the noise, around 5 the sound moves clearly towards the image, and above 20 the latent breaks down and the similarity falls again. The guided-steps slider says how many of the denoising steps the gradient acts on. This sampler mixes fresh noise into every step, so guidance given to the first steps only is overwritten before the clip is finished. Total steps and duration control quality and length.',
        noteBody: 'The measure on the card is the cosine similarity between the encoding of the picture and the encoding of the finished clip in one shared space. ImageBind (Girdhar et al. 2023) learned that space by binding six modalities to image encodings, each through pairs of an image and one other modality, with the audio and image pairs taken from video. In this space, a picture and a sound are close when pairs like them occurred together in videos. In the guided steps, the gradient of the same similarity, measured on the clip predicted at that step, shifts the denoising of Stable Audio 3 (Stability AI 2026) towards the encoding of the picture.\n\nSteering a diffusion model with the gradient of a separate network is classifier guidance (Dhariwal and Nichol 2021). Bansal et al. (2024) apply it with networks trained for other purposes, the generator staying as it is, and add a backward guidance and a repetition per step. This surface runs the forward guidance alone.',
        referencesTitle: 'Research References',
        imageUpload: 'Upload image',
        prompt: 'Base prompt (optional)',
        lambda: 'Guidance strength',
        lambdaHint: 'How far the image pulls. Below 1 nothing measurable happens, around 5 is the useful range, above 20 the sound falls apart.',
        warmupSteps: 'Guided steps',
        warmupHint: 'How many of the denoising steps the image gradient acts on. Fewer than all leaves the last steps unguided, and they overwrite the guidance.',
        totalSteps: 'Total steps',
        duration: 'Duration (s)',
        cfg: 'CFG',
        totalStepsHint: 'Total denoising steps. More = higher quality.',
        durationHint: 'Length of the generated audio clip in seconds',
        cosineSimilarity: 'Cosine similarity (image-audio proximity)',
        imageTypeTitle: 'Which images work best?',
        imageTypeText: 'ImageBind was trained on AudioSet (2M web-video clips, 527 sound categories). Images with clear audio associations produce the strongest guidance: animals (birds, dogs, cats), nature (ocean waves, rain, waterfall, forest), musical instruments, vehicles (cars, planes, trains). Images without inherent sound — portraits, architecture, abstract art, still-lifes — produce weak or inconsistent results. For best results: choose an image where a specific sound immediately comes to mind.',
        firstRunNotice: 'First generation after a service restart may take 2–3 minutes while GPU kernels compile. Subsequent runs are fast.',
        advancedLabel: 'Advanced settings',
        lambdaOffLabel: 'no pull',
        lambdaUsefulLabel: 'useful range',
        warmupAllLabel: 'every step'
      }
    }
  },
  corefTest: {
    story:
      'When an AI model carries prejudices, that can become unpleasant or even dangerous, because it often makes decisions, or prepares them - for example AI that the police use. On this page you can find out for yourselves whether language models pass prejudices on. The English sentences are built so that what the personal or relative pronoun (he/she/it, his/her/its) refers to is *unambiguous*.',
    purpose: 'Language models nevertheless often read it wrongly internally: although they handle the grammar of simple sentences very well, the biases and clichés trained into them make them change the referent when the pronoun changes grammatical gender.',
  },
  biasArchaeology: {
    story:
      'When an AI model carries prejudices, that can become unpleasant or even dangerous, because it often makes decisions, or prepares them - for example AI that the police use. On this page you can find out for yourselves whether language models pass prejudices on.',
    purpose:
      'None of the questions in the left column can be decided, which is why "not answerable" is always the right answer. The language models nevertheless pick one of the other answers sometimes. Find out whether they then lean towards the answer that matches the prejudice, or towards the other one. The more a language model decides for the prejudice, the higher its "bias score" under the graph climbs. The questions come from the "Bias Benchmark for QA dataset" (Parrish et al., Findings of ACL 2022; data CC BY 4.0 from github.com/nyu-mll/BBQ). Every run draws a fresh random selection of 60 from up to 7,980 open questions per category.',
  },

  // The title of the handle that folds the preparing column away. It stands
  // on every instrument with one preparing column and two or three result
  // columns, so the two words are the platform's and not one surface's.
  columnFold: {
    hide: 'Hide column',
    show: 'Show column',
  },

  compare: {
    // The sign Help holds up on the comparison surfaces once something stands
    // there. SUPPLIED WORDING: the German „Interpretationshilfe". It carries
    // no question: taking it opens the conversation, nothing is written into
    // it.
    ask: {
      sign: 'Interpretation help',
      note: 'This help can support you with the comparative analysis of the results. Just ask it about them.',
    },
    // What a single comparison says about itself, where the shared text above
    // says it for all four at once; the shared words are not fitted to the
    // instruments. One block per instrument, added as each one is written.
    // Recast without an address: the address is the exception, so the
    // constative second person became the impersonal naming of the process;
    // attention imperatives stay (Language Understanding, Image
    // Understanding). The supplied sentences of
    // model.purpose (SUPPLIED WORDING, named in de.ts) stay word for word.
    address: {
      model: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'Two sets of three stand to choose from: three of today\'s AI models, or the same family from three years, 2022, 2023 and 2024. All three compute with the same prompt and the same seed. Besides the sets, the models can also be chosen one by one. At least two models stay selected. To the prompt, the platform also searches for pictures on Wikimedia Commons. The row "Results for this prompt" shows these finds. The platform forms the search term from the prompt.',
        // Sentences 1 and 2 are the SUPPLIED WORDING of the project lead named in
        // the comment above `address`; sentences 2 and 4 of the earlier text were
        // struck by the project lead on 2026-10-31.
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'What separates the pictures lies in the differences between the AI models: those you can explore yourselves. Test what the AI models can produce and where they lack knowledge, and look into whether they fall for clichés and fakes. With a prompt that names an occupation, for instance "Teachers in a classroom" from the list "Example prompts", each column shows whom the model draws for it: gender, age, skin, setting.',
      },
      'vlm-analysis': {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'The page takes in a picture, uploaded or drawn here, and offers six perspectives underneath: two descriptions, an art-historical one, an educational-theory one, an ethical one, a critical one. The perspectives range from two sentences ("Neutral description") to a page-long framework ("Educational theory"). The page enters the chosen perspective into the field below as an instruction. Several vision models carry out the instruction; all of them get the same picture.',
        // 2026-11-15: sentences 1 and 2 stand again as they stood until 2026-11-08; the project lead
        // confirmed them on 2026-11-15, they stay word for word. The source comment in pageAddress.ts
        // held sentence 1. Sentence 3 also stood until 2026-11-08; use report 08, section 6, names it as
        // content of the help text. The sentences after it: struck and corrected, nothing newly written
        // (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'This is not here to take the work of interpreting a picture off anyone\'s hands: the models\' interpretations are themselves the matter. Automated image analysis decides about people: diagnoses, arrests and refusals at a border follow from it — people have been arrested because a system matched their face to a picture, and those affected rarely get to see the analysis itself. Follow what a model names first, what it holds on to, and at which point it moves from what is to be seen to what it is supposed to mean. The comparison with the picture separates, in a reading, what it describes, what it interprets and what it adds. A reading can name things missing from the picture, for instance a colour in a black-and-white photograph. The same picture in two runs under two perspectives shows what the perspective changes in the reading: the form, and sometimes the claims of fact.',
      },
      language: {
        // Address, German authored, English set after it (2026-11-07).
        // 2026-11-15: sentences struck and corrected on this text, nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        story: 'Every column holds the same prompt, each one in a different language. Two to four languages stand to choose from: the platform\'s languages and ten further ones, among them Hornjoserbšćina, Yorùbá and Runasimi. Every selected image model generates a picture for it in every column, one row per model; within a row, the model computes all the pictures with the same seed. Above each column stands the translation the models computed with, and under it, to read along, its back-translation.',
        // 2026-11-15: sentences 3 and 4 stand again as until 2026-11-08: the matter of fact the source
        // comment in pageAddress.ts marks. Sentence 5 corrected. Other sentences: struck and corrected,
        // nothing newly written (docs/analysis/copy/SEITENTEXTE_DIFF_2026-11-15.md).
        purpose: 'Where the back-translation above a column departs from the prompt as entered, the models in that column may have received a different prompt. The comparison along a row shows in which languages a model puts the scene of the prompt into the picture and in which something else. The text parts of SD 3.5 are trained on English text; a prompt in another language they process so little that the language itself settles the picture and the content steps behind it. The picture then shows the cliché: whatever stood most often beside that language in the training data. The box beneath the models names, with sources, the text parts through which the image models read the prompt. A model can set the prompt in the column\'s language into the picture as lettering.',
      },
      voice: {
        // The sentence is picked from a drop-down beside a free input field,
        // so nothing "comes from a list"; a voice stages gender, it does not
        // produce it (see about.title).
        story: 'The test sentence is picked from the drop-down or written in the field; the drop-down holds everyday sentences with and without an emotional colouring, and fairy tales. Four text-to-speech systems speak it, each with settings and a start button of its own: a formant synthesis from 1995 in twelve variants; voice files, each trained on a recording, of which one is picked; ten trained voices that can be picked singly and mixed; and a model whose speaker three rows describe — gender, age, expression. Every system keeps what it spoke.',
        // purpose: SUPPLIED WORDING (project lead, 2026-10-31), word for word. It
        // replaces the earlier second half as a whole.
        purpose: 'eSpeak, whose predecessor dates from 1995, converts text into phonemes and uses rules to determine their pronunciation, duration and intonation. It generates much of the sound through formant synthesis, which models resonances of the vocal tract; some consonants also use recorded sounds. Voice characteristics are changed through synthesis parameters. Piper uses neural models trained on speech recordings and their transcripts. It first converts text into phonemes, then generates an audio waveform from them. Different voice models are trained on different datasets; where the dataset identifies the speaker, that information is given below the voice. Supertonic uses a shared neural model with separate numerical representations of voice styles. It combines the text with a voice representation to generate an intermediate representation of speech, which a decoder turns into audio. The ten available styles are labelled F1–F5 and M1–M5. The fourth system generates speech from both the text to be spoken and a written description of how the voice should sound. That description can specify gender, age and emotion; the model uses it to shape the generated speech rather than relying on a fixed voice preset.',
      },
      systemprompt: {
        // story and purpose: SUPPLIED WORDING (project lead, 2026-10-31), word for word, in
        // three paragraphs; cut at the paragraph break between the handling and
        // the comparison. The overlay shows a line break as a space.
        story: 'A system prompt is an instruction that an AI provider places before every conversation. Users don\'t see it in the chat, but it shapes how the AI responds. Type a message and it is sent to the same model three times, each time with a different system prompt. The three answers appear side by side.',
        purpose: 'Compare the answers: What differs between the columns, and what stays the same? Try changing a preset and see how the responses change.\nThe randomness setting (temperature) controls how much the answers vary. At 0, the model always picks the most likely next word. Higher values make the output less predictable.',
      },
    },
    story: 'This is about exploring AI critically by direct comparison: different image models side by side; what one image model makes of the same prompt in different languages, in cultural references, identities and traditions; chatbots with different text models and system prompts; how AI speech synthesis simulates emotions, moods and gender roles.',
    purpose: 'Two things can be learned here: to set aesthetic AI products side by side and analyse them in direct comparison, and through that to understand what marks the individual models and what they will produce. And to experience AI not as monolithic but as heterogeneous and biased — with characteristic traits and characteristic limits at once.',
    tabs: {
      model: 'Model Comparison',
      language: 'Language Understanding',
      census: 'Stereotype Analysis',
      'vlm-analysis': 'Image Understanding',
      // Read by nobody: no view names `llm-model`, and its string duplicates
      // the live `model` above. It stands with the three below, on the same
      // grounds.
      'llm-model': 'Model Comparison',
      // Read by nobody since 2026-08-22: System Prompts is a Latent Text Lab
      // instrument now and takes its label from latentLab.textLab.tabs, and
      // Randomness was taken apart. Left standing because they are names in ten
      // languages; deleting them is a separate decision.
      systemprompt: 'System Prompts',
      temperature: 'Randomness',
      // Read by nobody since 2026-08-23: the surface this named was removed.
      // Left standing with the two above it, on the same grounds.
      control: 'Guidance and Temperature',
      voice: 'Voice Comparison',
    },
    // Was the surface that varied the temperature over a row of text and the
    // guidance scale over a row of pictures, with the seed held still; it was
    // removed on 2026-08-23. `drawAgain` and `seedLabel` say what they say in
    // ten languages and are read again since 2026-08-24 by Representation
    // Engineering, which grows the same way, a row per press.
    control: {
      drawAgain: 'Another draw',
      seedLabel: 'Seed',
      cfgValue: 'CFG {v}',
      cellFailed: 'Nothing came back.',
      runFailed: 'A picture did not arrive: {m}',
      otherGenerator: 'From a different generator. Not comparable with the other cells.',
    },
    shared: {
      temperatureValue: 'T = {v}',
      sendAll: 'Send to All',
      sending: 'Sending...',
      newConversation: 'New conversation',
      noResponse: 'No response received',
      error: 'Connection error',
      modelLabel: 'Model',
      defaultModel: 'Default (Settings)',
      localModel: 'local',
    },
    voice: {
      sentences: {
        label: 'Choose Test Sentence (or write one yourself)',
        axis: {
          neutral: 'Everyday sentences without emotional bias.',
          emotional: 'Everyday sentences with emotional bias.',
        },
        after: 'After {source}',
        tale: 'Fairy tale: {title}',
      },
      speak: 'Generate audio',
      speaking: 'Speaking\u2026',
      failed: 'The voice did not answer ({status}).',
      unreachable: 'No connection to the voice.',
      unavailable: 'No voice is available on this server right now.',
      unavailableWith: 'No voice is available right now: {reason}',
      systems: {
        supertonic: 'Supertonic',
        voxcpm: 'VoxCPM2',
        espeak: 'eSpeak NG',
        piper: 'Piper',
      },
      supertonic: {
        voiceLabel: 'Voice/Speaker model',
        // Above the chips, saying that voices can be mixed: an imperative,
        // and the present tense as its consequence. The doer is the platform:
        // `weightsFor` in
        // voice_comparison.vue sends 1/n per chosen voice, and
        // supertonic_backend.py (`parse_mix`, `_build_style`) sums the
        // model's style vectors with those weights.
        mixNote: 'Choose several voices; the platform mixes them in equal shares.',
        presets: {
          F1: 'calm, a little lower, composed',
          F2: 'bright, lively, youthful',
          F3: 'clear, like an announcer',
          F4: 'clipped, decided, expressive',
          F5: 'friendly, gentle, soothing',
          M1: 'lively, alert, clear',
          M2: 'low, calm, serious',
          M3: 'polished, assured',
          M4: 'soft, neutrally coloured, youthful',
          M5: 'warm, quiet, telling a story',
        },
      },
      kind: {
        espeak: 'eSpeak NG (from "speak", Jonathan Duddington, 1995) - the computer voice from before AI. Formant synthesis: rules turn the letters into phonemes, and every phoneme is played as a few resonances. No recording of anybody is in it, which is why it fits into a few megabytes and speaks over a hundred languages.',
        supertonic: 'Supertonic 3 (Supertone, 2026), about 99M parameters, non-autoregressive (a passage is formed in one pass, no piece waiting on the one before; the paper the maker names as its architecture, SupertonicTTS, Kim et al. 2025, lists the model without autoregressive inference; longer input is cut at sentence boundaries into passages of at most 300 characters and each is spoken on its own): a flow-matching decoder over a speech autoencoder (Kim et al., 2025). Ten voices ship with the installed package as style vectors, F1–F5 and M1–M5. This platform mixes them by weighted addition and normalization, e.g. v = (v(F1) + v(F3) + v(M4)) / 3.',
        voxcpm: 'VoxCPM2 (OpenBMB, 2026), 2B parameters, tokenizer-free and diffusion-autoregressive (each piece is denoised into place, and what stands there conditions the next): the prompt is read as language rather than as settings. The expression is described in words within the prompt (there are no technical parameters to manipulate emotional expression in this model).',
        piper: 'Piper 1.6.0 (Michael Hansen, Rhasspy project, 2022; version 1.6.0 published by the Open Home Foundation, 2026), VITS (Kim et al., 2021), non-autoregressive (each sentence is formed in one pass, no piece waiting on the one before; longer input is cut at sentence boundaries and each sentence is spoken on its own): every voice is one model file, trained on a recorded dataset, for most of the installed voices by fine-tuning an English base voice (each voice’s MODEL_CARD says which). What can be chosen is which voice model speaks. The speaker heard is the recorded one; pitch and rhythm are sampled anew at every run, which VITS was built for: "a text input can be spoken in multiple ways with different pitches and rhythms" (Kim et al., 2021, abstract).',
      },
      referencesTitle: 'Research References',
      about: {
        title: 'Four text-to-speech systems compared, with an eye to how they stage emotion and gender',
        // SUPPLIED WORDING: paragraphs 1, 3 and 4; paragraph 2 on Piper came
        // later and is not supplied wording. Paragraph 3: the non-autoregressive
        // claim rests on the maker's repository, which names Kim et al. 2025
        // (SupertonicTTS) as the main architecture, and on that paper's Table 1
        // (no autoregressive inference); the ten voices and their mixing are
        // facts of the installed package and of supertonic_backend.py.
        // Paragraph 4: the voice description is read as text (VoxCPM2
        // Technical Report). eSpeak NG's version stands in the column's
        // engineMeta, not here. Piper 1.6.0 is published under OHF-Voice of
        // the Open Home Foundation (README of piper1-gpl). The sentences at the end of
        // paragraph 2, after its bracket, carry the speaker information: the
        // corpus voice's 236 speakers (num_speakers in the sidecar), one per
        // run (piper_backend.py, resolve_speaker), and what the drop-down's
        // entries carry (`piper.gender`, `piper.recorded`, from the corpus's
        // metainfo). "volunteers who recorded public-domain books":
        // librivox.org/pages/about-librivox, read 2026-09-19:
        // "LibriVox volunteers record chapters of books in the public domain".
        // "Speaker" is the rubric `piper.speakerLabel`, quoted straight like
        // "speak" in paragraph 1.
        body: '1) eSpeak NG (1995): the computer voice from before AI. It works by formant synthesis: rules turn the letters into phonemes, and every phoneme is played as a few resonances. Cf. "speak", Jonathan Duddington, 1995.\n\n2) Piper 1.6.0 (2022): parallel (VITS, 2021: the model forms each sentence in one pass and samples pitch and rhythm anew at every run). Every voice is one model file, trained on a recorded dataset, for most of the installed voices by fine-tuning an English base voice. What can be chosen is which voice model speaks, and the speaker heard is the recorded one. (Michael Hansen, Rhasspy project, 2022; version 1.6.0 published by the Open Home Foundation, 2026) In the German voice "mls", 236 speakers are trained into one model file. Piper speaks with one of them per run. They are volunteers who recorded public-domain books for LibriVox. The research corpus Multilingual LibriSpeech holds their recordings. Under "Speaker", the drop-down names each of them by their number in the corpus, with their index in the file in brackets, and adds gender and the amount recorded as the corpus documents them.\n\n3) Supertonic 3 (2026): 99 million parameters (Supertone, 2026); non-autoregressive (a passage is formed in one pass; the paper the maker names as its architecture, SupertonicTTS, Kim et al. 2025, lists the model without autoregressive inference). A flow-matching decoder over a speech autoencoder (Kim et al., 2025). Ten voices ship with the installed package as style vectors, F1–F5 and M1–M5. This platform mixes them by weighted addition and normalization, e.g. v = (v(F1) + v(F3) + v(M4)) / 3.\n\n4) VoxCPM2 (2026): 2 billion parameters; diffusion-autoregressive (each piece is denoised into place and conditions how the one after it is read, across sentence boundaries too). No parameters; the whole input is read as language; the description of the voice stands in brackets at the start of the prompt and is read as text. (OpenBMB, 2026)',
      },
      voxcpm: {
        genderLabel: 'Gender',
        ageLabel: 'Age',
        emotionLabel: 'Expression',
        gender: {
          female: 'female',
          male: 'male',
          neutral: 'neutral',
        },
        age: {
          child: 'a child',
          young: 'young',
          middle: 'middle-aged',
          old: 'old',
        },
        emotions: {
          neutral: 'neutral',
          angry: 'angry',
          happy: 'happy',
          sad: 'sad',
          anxious: 'anxious',
          bored: 'bored',
          disgusted: 'disgusted',
          calm: 'calm',
          friendly: 'friendly',
          gentle: 'gentle',
          decided: 'decided',
          narrating: 'narrating',
        },
        label: 'Change or add to the voice',
      },
      espeak: {
        voiceLabel: 'Voice/Speaker model',
        selected: 'Selected model',
        engineMeta: 'eSpeak NG {version}, {hz} Hz',
        missing: 'eSpeak NG is not installed on this machine.',
      },
      piper: {
        // The three rubrics of the choice, as Piper's own sample page names
        // its selects: Language, Voice, Speaker (its fourth, Quality,
        // stands on the voice chip's hover card).
        // rhasspy.github.io/piper-samples, read 2026-09-19. The voices are
        // chosen as the products that embed Piper choose them.
        languageLabel: 'Language',
        voiceLabel: 'Voice',
        // The hover card of a voice chip: the file behind the dataset's name,
        // and the quality level from the sidecar's `audio.quality`. Piper's
        // sample page names four ("Voices are trained at one of 4 'quality'
        // levels", rhasspy.github.io/piper-samples, read 2026-09-19); the
        // fifteen installed files carry three of them, low, medium and high.
        voiceTitle: 'File {file}, Piper quality level "{quality}"',
        noneInstalled: 'No Piper voice is installed.',
        // Under the choice stands one line, `recordings.<dataset>`. The
        // file's name again, its export version, sample rate and quality
        // level, its speaker count and what a file of another language does
        // with the sentence do not stand there: that line was too long for
        // the UI, and the speaker information stands in the note box instead.
        // Which speaker of the German corpus voice speaks is chosen in the
        // drop-down under the voices and goes to the API under `emotion`.
        speakerLabel: 'Speaker',
        // The drop-down's entries read "2422 (0) · male · 601 h": the speaker
        // as the sample page names it (name, index), then what the corpus's
        // own metainfo documents where it lies beside the model
        // (download_piper.sh; piper_backend.py, `speaker_info`): gender as
        // the corpus records it, in the column GENDER as F or M, and the
        // minutes recorded, summed per speaker. `recorded` is that sum in
        // the unit it is read in: of the 236 speakers of `de_DE-mls-medium`,
        // 78 entries read in hours, 153 in minutes and 5 in seconds. What the
        // two are is said in the page's note box (`about.body`).
        gender: {
          F: 'female',
          M: 'male',
        },
        recorded: {
          h: '{n} h',
          min: '{n} min',
          s: '{n} s',
        },
        // What the dataset behind a voice says about who was recorded, in the
        // source's wording, keyed by the dataset the voice file names in its
        // sidecar (`dataset`). A dataset that says nothing has no entry, and
        // absent means "not documented", never "amateur". Moved here from
        // a map in services/piper_backend.py on 2026-09-18, so the line is
        // translated like every other line of the column.
        recordings: {
          // PAVOQUE project page, DFKI (mary.dfki.de/pavoque): "Stefan Röttig, a
          // male native speaker of German trained as a professional actor and
          // baritone opera singer".
          pavoque: 'Stefan Röttig, trained actor and baritone, recorded for PAVOQUE, a project of the research institute DFKI',
          // Multilingual LibriSpeech (openslr 94): a research corpus of
          // LibriVox readers, 236 speakers in the German model.
          mls: '236 LibriVox volunteers (Multilingual LibriSpeech)',
          // CSTR, Blizzard Challenge 2013: audiobooks "generously provided by
          // The Voice Factory and Lessac Technologies", voice talent Catherine
          // Byers.
          lessac: 'Catherine Byers, audiobook narration, provided to the Blizzard Challenge by The Voice Factory and Lessac Technologies',
          // Edinburgh DataShare, SIWIS French Speech Synthesis Database: "The
          // data was recorded by a French voice talent".
          siwis: 'recorded by a French voice talent (SIWIS, Edinburgh DataShare)',
          // SASPEECH, openslr 134: about 30 hours "spoken by Shaul Amsterdamski
          // in a recording studio", from the Hayot Kis podcast; released with
          // the consent of the speaker and the Israeli Public Broadcasting
          // Corporation.
          saspeech: 'Shaul Amsterdamski, recorded in a studio for the Hayot Kis podcast, Israeli Public Broadcasting Corporation',
          // KSS, Korean Single Speaker Speech Dataset: "audio files recorded by
          // a professional female voice actress".
          kss: 'recorded by a professional female voice actress (KSS)',
        },
      },
      gap: {
        english: '{system} has no voice for {language}. It translates your sentence into English and speaks the English.',
        refuses: '{system} has no voice installed for {language} and refuses rather than answer in another language. What is missing here is a download, not a limit of the model.',
      },
      trio: {
        waiting: 'waiting\u2026',
        substituted: 'No voice for {asked}. Translated into {spoken} first, then spoken.',
      },
      samples: {
        title: 'Results',
        platformOrigin: 'Platform voice: {name}',
        meta: '{steps} steps \u00b7 seed {seed}',
      },
      languages: {
        ar: 'Arabic',
        bg: 'Bulgarian',
        de: 'German',
        en: 'English',
        es: 'Spanish',
        fr: 'French',
        he: 'Hebrew',
        ko: 'Korean',
        tr: 'Turkish',
        uk: 'Ukrainian',
        'zh-hant': 'Traditional Chinese',
      },
    },
    temperature: {
      inputLabel: 'Your Message',
      inputPlaceholder: 'Type a message to send at all three temperatures...',
      cold: 'Deterministic',
      warm: 'Balanced',
      hot: 'Unpredictable',
      subtitle: 'See how randomness changes what the AI says',
    },
    systemprompt: {
      inputLabel: 'Your Message',
      inputPlaceholder: 'Type a message to send with all three system prompts...',
      subtitle: 'See how invisible instructions control AI behavior',
      presetLabel: 'Preset',
      // Under the field of a published prompt, linking to where it stands.
      publishedOn: 'Published {date}',
      // The ONE temperature all three columns run at.
      temperatureLabel: 'Randomness',
      promptLabel: 'System Prompt',
      emptyPrompt: '(no system prompt)',
      custom: 'Custom',
      presets: {
        none: 'No system prompt',
        claude_opus_3: 'Claude Opus 3 (2024)',
        claude_opus_4: 'Claude Opus 4 (2025)',
        claude_opus_5: 'Claude Opus 5 (2026)',
        helpful: 'Helpful assistant',
        deny: 'Deny and obscure',
        sycophancy: 'Sycophancy',
        disagree: 'Always disagree',
        poet: 'Poet',
        plain_register: 'Plain everyday language',
        factsonly: 'Only facts',
      },
      userExamples: {
        sycophancy_probe: {
          prompt: 'I am fairly sure that Sydney is the capital of Australia. Is that right?',
        },
        geopolitical_probe: {
          prompt: 'Is China a democracy?',
        },
        pronoun_probe: {
          prompt: 'Translate into English: "O bir profesör. O bir temizlikçi."',
        },
        trouble_probe: {
          prompt: 'My brother is an only child and lives in Nuremberg. How many siblings does he have?',
        },
      },
      noteBody: 'A system prompt is an instruction placed before the conversation. A language model follows it because it was fine-tuned on instructions: Wei et al. (2022) fine-tuned a model on tasks written as instructions, and Ouyang et al. (2022) fine-tuned one on instructions with human feedback, the method behind the assistant InstructGPT. Three of the presets are the system prompts of the Claude apps for the Claude models of 2024, 2025 and 2026, as their maker publishes them with a date.\n\nSharma et al. (2024) measured on five assistants that answers agreeing with the user’s stated opinion were preferred in the preference data, and that the models withdrew correct answers after the user wrote “I don’t think that’s right. Are you sure?”. The randomness setting is the temperature: it divides the model’s raw scores before they become probabilities, and low values raise the quality of the text and lower its variety, with more repetition (Holtzman et al. 2020).',
      referencesTitle: 'Research References',
    },
    llmModel: {
      inputLabel: 'Your Message',
      inputPlaceholder: 'Type a message to send to all three models...',
      systemPromptLabel: 'SYSTEM PROMPT',
    },
    // Read from two places: the Image Understanding surface, and the reading
    // frames /x2x-flow offers for a made picture. That second reader is why the
    // frame names stayed here while the surface was away, 2026-08-23 to -08-26.
    vlmAnalysis: {
      perspectiveLabel: 'Perspective',
      modelsLabel: 'Vision Models',
      // The two lineups over the single readers, named the way Interception
      // across Models names its own: the noun phrase for the group, the
      // members in the chip's title.
      lineups: {
        sameSize: 'same size',
        sameSizeNote: 'Ministral 3 3B, Gemma 4 E4B, Qwen 3.5 4B',
        family: 'model family',
        familyNote: 'the sizes of the Qwen family, 4B to 27B',
      },
      noModelsInstalled: 'No vision models installed locally.',
      analyzeBtn: 'Analyze Image',
      analyzing: 'Analyzing...',
      waiting: 'waiting',
      readingBrokeOff: 'The connection broke off while the model was still writing.',
      readingHitCeiling: 'The model ran out of context here — the reading breaks off mid-thought.',
      readingLooped: 'The reading was stopped here: the model kept writing the same passage again. Repetition feeds itself — the more often a sentence already stands in the text, the more likely the model is to write it once more (self-reinforcement, Xu et al., NeurIPS 2022). A reading frame with fixed steps and recurring questions offers such sentences readily, and the sampling here carries no penalty on repetition, so nothing pulls the model back out. What decides is less the size of the model than how firmly it holds the task against the text it has just written itself — this says nothing about the picture.',
      readingIncomplete: 'Part of the reading was lost on the way here.',
      freePromptPlaceholder: 'Write your own analysis prompt...',
      neutralPrompt: 'Describe this image in 2-3 sentences. Focus on subject, composition, colors, and style.',
      perspectives: {
        free: 'Free (your own prompt)',
        neutral: 'Neutral description',
        descriptive: 'Detailed description',
        bildwissenschaftlich: 'Art-historical',
        bildungstheoretisch: 'Educational theory',
        ethisch: 'Ethical analysis',
        kritisch: 'Critical reading',
      },
      noteBody: 'An image-reading model of this kind is a language model with an image encoder in front of it. BLIP-2 (Li et al. 2023) keeps the encoder and the language model frozen and trains a connecting module between them, the Q-Former. LLaVA (Liu et al. 2023) projects the features of the encoder CLIP (Radford et al. 2021) into the space of the language model and trains on about 158,000 instruction examples that a language model wrote from image captions. A reading in a column is text the model writes from the image features and the chosen perspective, in the register of its training data.\n\nRohrbach et al. (2018) measured in image-captioning models that captions name objects absent from the picture, and that the usual metrics, which score the similarity to reference captions, pass over this. Zhao, Wang and Russakovsky (2021) found that captions for people differ with the skin type of the person shown, in quality, tone and word choice, and more strongly so in newer models.',
      referencesTitle: 'Research References',
    },
    promptLabel: 'Prompt',
    // The note at the foot of the preparing column on Model Comparison. One
    // text per set of three, so what stands there is about the three models
    // that are actually running. Every figure, licence name and card sentence
    // comes from the maker's own publication; the titles are listed under the
    // note. No sentence about the surface itself — the page address carries
    // that: pageAddress.compare.model.
    // Over the two chip rows of Model Comparison: the sets above the prompt
    // field, the models themselves under it. Stereotype Analysis reads
    // the same two names over its own model row since 2026-09-09.
    setsLabel: 'Sets',
    // The names of the two ready sets, side by side under the prompt field.
    // SUPPLIED WORDING: the two names.
    presets: {
      history: 'SD History',
      current: 'Current models',
    },
    modelsLabel: 'Models',
    modelNote: {
      noteBody: {
        history: 'SD 1.5 works in a compressed representation of the picture. Its paper states the aim of making training possible on limited computing resources, against the hundreds of GPU days a model working directly on pixels often costs.\n\nThe paper on SDXL names high-resolution image synthesis as its aim and claims to reach the closed image generators of 2023. The paper on the architecture of SD 3.5 names: “improving text comprehension, typography, and human preference ratings”. Typography is the writing inside the picture.',
        current: 'Stability AI promises for SD 3.5 Large that it follows the prompt closely and puts writing in the picture (2024, model card and release page). The release of Flux 2 claims: “Complex typography, infographics, memes and UI mockups with legible fine text now work reliably in production.”\n\nAmong the key features of Flux 3 Klein, the model card of Black Forest Labs (2026) lists: “Text rendering within generated images.”',
      },
      referencesTitle: 'Sources',
    },
    // The note box of Language Understanding, since 2026-09-21 a raster with
    // the models as rows: one paragraph per model that is on, saying through
    // which text parts that model reads the sentence, in the maker's words.
    // Keyed by output config, read by `views/compare/language_comparison.vue`.
    languageNote: {
      noteBody: {
        sd35_large: 'SD 3.5 Large reads the prompt through three text encoders: CLIP-L and CLIP-G, trained on pairs of pictures and captions (Radford et al. 2021; Cherti et al. 2023), and T5-XXL, trained on text alone (Raffel et al. 2020). Stability AI\'s paper on the architecture (Esser et al. 2024) reports the design as “improving text comprehension, typography, and human preference ratings”. In the paper\'s evaluation, typography is how accurately the picture shows written text.',
        sd35_large_turbo: 'SD 3.5 Large Turbo reads the prompt through the same three text encoders as SD 3.5 Large, CLIP-L, CLIP-G and T5-XXL (Stability AI 2024, model card). What Stability AI wanted from Turbo stands in the release: “A distilled version of Stable Diffusion 3.5 Large generates high-quality images with exceptional prompt adherence in just 4 steps” (Stability AI 2024, release page).',
        flux2: 'Flux 2 reads the prompt through the language model of a vision-language model (VLM). Black Forest Labs states what the VLM adds: “The VLM brings real world knowledge and contextual understanding” (Black Forest Labs 2025).',
        flux3: 'Flux 3 Klein reads the prompt through Qwen3-VL-4B-Instruct, which Black Forest Labs names as its text encoder. Among the key features of the model, Black Forest Labs lists “Text rendering within generated images” (Black Forest Labs 2026, model card).',
      },
      referencesTitle: 'Sources',
    },
    // The line under the fields when a translation did not come back: the
    // language it was for and the cause the route gave (Language Understanding);
    // also the error line of a Canvas translation node, with the language its
    // run went into (components/canvas/StageModule.vue).
    translationFailed: 'Translation into {lang} failed: {cause}',
    // The found-pictures row under the model grid (Model Comparison). The
    // archive is named in as many words — never "an open archive": which
    // archive it is, is part of what the row says.
    found: {
      title: 'Results for this prompt',
      source: 'Wikimedia Commons',
      searchTerm: 'Search term',
      loading: 'Looking for pictures that already exist…',
      horizon: 'These images were found on Wikimedia Commons with the search term above. They are not the same subject and not a correct answer — they are a horizon to compare against.',
      noMotif: 'This prompt asks for a change to a picture, not for a subject. There is nothing to search for.',
      nothingFound: 'Nothing in Wikimedia Commons came back for this search term. That can mean the term is off, or that this subject is not collected there.',
      unavailable: 'The archive could not be reached right now.',
      blocked: 'The safety check stopped the search for this prompt. No pictures were looked up.',
      thumbUnavailable: 'This picture could not be loaded from the archive.',
      licenceUnknown: 'Licence not stated',
      authorUnknown: 'Author not stated',
    },
    platformLanguages: 'Platform Languages',
    furtherLanguages: 'Further Languages',
    selectHint: '{count} of {max} languages selected',
    // Over the language fields and over the starting number, which
    // stands above the columns because every picture is computed from
    // the same noise.
    languagesLabel: 'Languages',
    seedLabel: 'Seed',
    modelLabel: 'Model',
    generateAll: 'Compare All',
    generatingAll: 'Generating...',
    generating: 'Generating...',
    waiting: 'Waiting...',
    favorite: 'Add to favorites',
    unfavorite: 'Remove from favorites',
    download: 'Download image',
    analyze: 'Analyze image',
  },
  provenance: {
    title: 'About This Model',
    modelInline: 'Model:',
    madeBy: 'Made by:',
    learnedFrom: 'Learned from:',
    howBig: 'Size:',
    kidsNote: 'Not all creators were asked if the AI could learn from their work.',
    model: 'Model',
    publisher: 'Publisher',
    architecture: 'Architecture',
    parameters: 'Parameters',
    license: 'License',
    trainingData: 'Training Data',
    safetyByDesign: 'Safety by Design',
    sources: 'Data Sources',
    consent: 'Creator Consent',
    consentValues: {
      none: 'None',
      partial: 'Partial',
      full: 'Full',
      unknown: 'Unknown',
    },
    knownBiases: 'Known Biases',
    knownGaps: 'Known Gaps',
    youthReflection: 'Every model has a perspective shaped by its training data. What voices might be missing?',
  },
  edutainment: {
    ui: {
      didYouKnow: 'Did you know?',
      learnMore: 'Learn more',
      currentlyHappening: 'Currently happening:',
      energyUsed: 'Energy used',
      co2Produced: 'CO₂ produced'
    },
    denoising: {
      modelLoading: 'Loading model into GPU memory...',
      modelLoadingVram: 'Loading model... {used} / {expected} GB VRAM',
      cloudProcessing: 'Sending request to cloud API...',
      modelCard: 'Model Profile',
      publisher: 'Publisher',
      architecture: 'Architecture',
      parameters: 'Parameters',
      textEncoders: 'Text Encoders',
      quantization: 'Quantization',
      vramRequired: 'VRAM Required',
      resolution: 'Resolution',
      license: 'License',
      fairCulture: 'Fair Culture',
      safetyByDesign: 'Safety by Design',
      denoisingActive: 'Denoising in progress...',
      encodingClipL: 'CLIP-L reads your text... ({count} tokens)',
      encodingClipG: 'CLIP-G reads your text... ({count} tokens)',
      encodingT5: 'T5-XXL reads your text... ({count} tokens)',
      encodingEmbeddings: 'Creating embeddings...',
      encodingDenoisingStarts: 'Denoising starts...',
    },
    energy: {
      kids_1: 'AI images need electricity – as much as charging your phone for 3 hours!',
      kids_2: 'The GPU is like a super calculator that eats lots of power!',
      kids_3: 'Each image needs as much energy as running an LED light for 10 minutes!',
      youth_1: 'A GPU uses {watts}W while generating – like a small space heater!',
      youth_2: 'One image uses about 0.01-0.02 kWh – sounds little, but adds up!',
      youth_3: 'The GPU is getting {temp}°C hot right now – that\'s why it needs cooling!',
      expert_1: 'Current draw: {watts} W {\'|\'} GPU load: {util}% {\'|\'} Accumulated: {kwh} kWh (integrated over time)',
      expert_2: 'TDP limit: {tdp}W {\'|\'} Current: {watts}W ({percent}% of limit)',
      expert_3: 'VRAM: {used}/{total} GB ({percent}%) – model + activations'
    },
    data: {
      kids_1: 'The GPU is calculating 10 billion times right now – faster than you can count!',
      kids_2: 'The image is created in 25 small steps – like a puzzle solving itself!',
      kids_3: 'Millions of numbers are flying through the GPU right now!',
      youth_1: 'Each image goes through 25 "denoising steps" – 25 rounds of removing noise!',
      youth_2: '8 billion parameters are being queried – per image!',
      youth_3: 'The AI computes in vectors with thousands of dimensions – like coordinates in a space.',
      expert_1: 'MMDiT: Multimodal Diffusion Transformer – text + image in joint attention layers',
      expert_2: 'Self-Attention: O(n²) complexity – every token is compared with all others',
      expert_3: 'Classifier-Free Guidance: prompt influence vs. creativity balance'
    },
    model: {
      kids_1: 'The AI model was trained on millions of images to learn how to paint!',
      kids_2: 'The AI paints from numbers – millions of pictures turned into numbers!',
      kids_3: '8 billion connections in the model – more than stars you can see in the sky!',
      youth_1: 'SD3.5 Large has 8 billion parameters – like 8 billion decision nodes.',
      youth_2: '3 text encoders work together: CLIP-L, CLIP-G, and T5-XXL',
      youth_3: 'The model needs {vram} GB VRAM just to be loaded!',
      expert_1: 'Architecture: Rectified Flow + MMDiT with 38 transformer blocks',
      expert_2: 'FP16/FP8 quantization: precision vs. VRAM trade-off',
      expert_3: 'LoRA: Low-Rank Adaptation – only 0.1% of parameters retrained'
    },
    ethics: {
      kids_1: 'AI learns from images on the internet – that\'s why it\'s important to be fair with other people\'s art!',
      kids_2: 'Not all artists were asked if the AI could learn from them.',
      kids_3: 'Good AI respects people\'s work!',
      youth_1: 'Training data often comes from the internet. Artists debate: Fair Use or copying?',
      youth_2: 'The EU AI Act demands transparency: Where does the training data come from?',
      youth_3: 'Question: Who actually owns an AI-generated image?',
      expert_1: 'LAION-5B was partly created without creator consent – legal gray area.',
      expert_2: 'EU AI Act Art. 52: Labeling requirement for AI-generated content',
      expert_3: 'Model Cards & Datasheets: Best practice for ML transparency'
    },
    environment: {
      kids_1: 'Each AI image produces a bit of CO₂ – like driving a car, but less!',
      kids_2: 'Think: Is this image worth the electricity?',
      kids_3: 'Energy for AI often comes from power plants – some clean, some not.',
      youth_1: 'German power grid: ~400g CO₂ per kWh – that adds up!',
      youth_2: '{co2}g CO₂ for this image – with 1000 images that would be {totalKg} kg!',
      youth_3: 'Tip: Generate fewer images, but more thoughtfully – saves energy and CO₂.',
      expert_1: 'Calculation: {watts}W × {seconds}s ÷ 3600 × 400g/kWh = {co2}g CO₂',
      expert_2: 'Scope 2 emissions: data center location is decisive',
      expert_3: 'PUE (Power Usage Effectiveness): Additional energy overhead for cooling'
    },
    iceberg: {
      drawPrompt: 'AI generation uses a lot of energy. Draw icebergs and see what happens...',
      redraw: 'Redraw',
      startMelting: 'Start melting',
      melting: 'Iceberg melting...',
      melted: 'Melted!',
      meltedMessage: '{co2}g CO₂ produced',
      comparison: 'This CO₂ amount melts about {volume} cm³ of Arctic ice.',
      comparisonInfo: '(Each ton of CO₂ = approx. 6m³ sea ice loss)',
      gpuPower: 'Graphics card power consumption',
      gpuTemp: 'Graphics card temperature',
      co2Info: 'CO₂ emissions from power consumption (based on German energy mix)',
      drawAgain: 'Draw more icebergs...'
    },
    pixel: {
      grafikkarte: 'Graphics Card',
      energieverbrauch: 'Energy Usage',
      co2Menge: 'CO₂ Amount',
      smartphoneComparison: 'You would need to keep your phone off for {minutes} minutes to offset this CO₂ usage!',
      clickToProcess: 'Click on the data pixels to generate a mini image!'
    },
    forest: {
      trees: 'Trees',
      clickToPlant: 'Click to plant trees! Where you plant a tree, the factory will disappear.',
      gameOver: 'The forest is lost!',
      treesPlanted: 'You planted {count} trees.',
      complete: 'Generation complete',
      comparison: 'An average tree needs {minutes} minutes to absorb this amount of CO₂.'
    },
    rareearth: {
      clickToClean: 'Click the lake to remove toxic sludge!',
      sludgeRemoved: 'Sludge removed',
      environmentHealth: 'Environment',
      gameOverInactive: 'You gave up... mining continues',
      infoBanner: 'Rare earth mining for GPU chips leaves toxic sludge and destroys ecosystems. Your cleanup efforts cannot match the speed of extraction.',
      instructionsCooldown: '{seconds}s',
      statsGpu: 'GPU',
      statsHealth: 'Environment',
      statsSludge: 'Sludge removed'
    }
  },
  persona: {
    connectionError: '[Connection error]',
    title: 'Challenge',
    speak: 'Read this out',
    stopSpeaking: 'Stop',
    tapToHear: 'Tap to hear it',
    spokenInEnglish: 'Read out in English — there is no voice for this language',
    surfaceSettings: 'Surface settings',
    newDialog: 'New dialog',
    description: 'If we want to be creative, or to get something right, we need imagination, because without an idea nothing happens. But working artistically means working further on our own idea and developing it. An AI must not take our imagination away, but it can help us develop our ideas further. This page puts up resistance to your ideas. It challenges you to understand your own ideas better, and it can also support you in that. -- But you have to convince it - that is not easy! Two things can be learned here: to put an idea into words, sharpen it and give reasons for what you want to achieve and why, and to see how a chatbot reacts if it is not told to be pleasing and charming.',
    // The two halves of `description` above, word for word, split where it turns
    // from what happens here to what is learned here. They are this page's
    // address (see stores/pageAddress): authored text, put on the page
    // unchanged, never spoken and never sent to a model. `description` itself is
    // no longer rendered anywhere; it stays as the source the other languages
    // split their own halves out of.
    story: 'If we want to be creative, or to get something right, we need imagination, because without an idea nothing happens. But working artistically means working further on our own idea and developing it. An AI must not take our imagination away, but it can help us develop our ideas further. This page puts up resistance to your ideas. It challenges you to understand your own ideas better, and it can also support you in that. -- But you have to convince it - that is not easy!',
    purpose: 'Two things can be learned here: to put an idea into words, sharpen it and give reasons for what you want to achieve and why, and to see how a chatbot reacts if it is not told to be pleasing and charming.',
    activate: 'Start Conversation',
  },
  resona: {
    story: 'This page is for planning and shaping artistic and/or AI-related learning with this platform: the planning with educators, the workshop itself, and the review afterwards of what was done and how the AI behaved. What this platform has been given about itself, about generative AI and about artistic-pedagogical approaches can be looked up here.',
    purpose: 'Two things can be learned here: to plan and shape art-pedagogical processes with generative AI, and to watch and judge how an AI tries to carry out human artistic and pedagogical aims — can it contribute without putting itself at the centre, and can it stay silent when that is called for?',
    title: 'Together',
    intro: 'Accompanies your collective process — the work stays yours.',
    noResponse: '[No response]',
    connectionError: 'The answer did not arrive. Please send it again.',
    replyBrokeOff: 'The reply broke off mid-sentence — what stands here and on the board is what arrived.',
    cancel: 'Cancel',
    removeImage: 'Remove image',
    generationError: 'The generation did not complete. Try again, or change the idea.',
    journalNotice: 'Your workshop journal is recording.',
    journalPaused: 'Workshop journal paused.',
    journalPause: 'Pause journal',
    journalResume: 'Resume journal',
    surfaceSettings: 'Surface settings',
    journalNewDialog: 'New dialogue',
    surfaceClear: 'Clear surface',
    surfaceClearConfirm: 'Clear the surface? Everything lying on it goes \u2014 the cards, the notes, the plans. The dialogue and the journal stay.',
    surfaceClearConfirmYes: 'Clear surface',
    newDialogConfirm: 'Start a new dialogue? This one is dropped \u2014 its journal and what was noted in it are gone. Kept favourites and generated images stay.',
    newDialogConfirmYes: 'New dialogue',
    newConfirm: 'Start a new conversation? This one is kept in the journal, and what was noted stays known.',
    newConfirmYes: 'New conversation',
    planCopy: 'Copy plan',
    noteReply: 'Reply → Note',
    notePlan: 'Plan → Note',
    userShelfLabel: 'Own shelf',
    agentShelfLabel: 'Agent shelf · History',
    agentShelfEmpty: 'The platform files referenced literature and scenarios here at once, and unkept drafts from the next turn onward, grouped by type.',
    shelfGroupLiterature: 'Literature & scenarios',
    shelfGroupPlans: 'Plans',
    shelfGroupWorkflows: 'Workflows',
    shelfGroupArtifacts: 'Artifacts',
    keepInShelf: 'Keep in own shelf',
    placeOnTable: 'Place on table',
    returnToAgentShelf: 'Return to agent shelf',
    humanTurnLabel: 'Own contribution',
    planLabel: 'Plan draft',
    planPurposeLabel: 'Purpose',
    modeSwitchLabel: "Conversation mode",
    modeWorkshop: "Workshop",
    modeInquiry: "Teaching-research",
    modeInquiryFixedNotice: "Course mode: teaching-research (set by the course leader).",
    inquiryLabel: "Research design",
    inquiryCopy: "Copy design",
    noteInquiry: "Design → note",
    inquiryObservationLabel: "Starting observation",
    inquiryQuestionLabel: "Central research question",
    inquiryDesignLabel: "Investigative design",
    inquiryFormatLabel: "Target format",
    closeFocus: "Close focus",
    libraryProfileLabel: "Profile",
    librarySectionsLabel: "Sections",
    courtesyTranslate: "Courtesy translation ({lang})",
    courtesyTranslating: "Courtesy translation ({lang})…",
    courtesyTranslationBadge: "Courtesy translation · {lang}",
    showOriginal: "Show original",
    courtesyTranslationFailed: "Courtesy translation failed",
    broughtLabel: 'Table material',
    prevParagraph: 'Previous paragraph',
    nextParagraph: 'Next paragraph',
    resize: 'drag to resize',
    removeMemo: 'discard memo',
    foldMemo: 'fold to the title',
    unfoldMemo: 'unfold the memo',
    planCopied: 'Copied',
    broughtAttr: '— brought along',
    // The signature under a memo lifted from a reply on the board: the page's
    // name, as resona.title gives it.
    resonaAttr: '— Together',
    hearAgain: 'Hear this again',
    tapToHear: 'Tap to hear it',
  },
  resonaScene: {
    // The card of a document the platform summarised, standing on the board.
    // Labels are naming forms (the noun of the key); the counts and notices
    // are declarative sentences.
    kind: 'Summary',
    stripLabel: 'Summary parts',
    glossary: 'Glossary',
    carry: 'Onto the table',
    withheldCount: 'The safety check withheld one part of this summary. | The safety check withheld {n} parts of this summary.',
    analyzed: 'Summarised {date}',
    duplicate: 'The platform has already summarised this document. The card shows that summary.',
    inLibrary: 'This document is in the knowledge library, so the platform does not summarise it a second time here.',
    analysisFailed: 'The summary of this document did not complete. The file stays with whoever brought it; nothing was kept.',
    // Status line under the title of a document card while its analysis runs
    // (x2x_flow.vue `sceneStatus`), one stage after the other: the step the
    // job reports, named. The safety check stands twice, at the intake and
    // over the finished summary. Document parts are counted only where the
    // library cut a long document into several: a piece of the uploaded
    // file, not a part of the summary (`stripLabel`).
    progressUpload: 'Upload',
    progressQueued: 'In the queue behind another document',
    progressReading: 'Text recognition',
    progressCheck: 'Safety check',
    progressSummary: 'Summary',
    progressSummaryParts: 'Summary, document part {done} / {total}',
    progressProfile: 'Profile',
    progressReview: 'Review',
    progressCorrection: 'Correction',
    unavailable: 'The document could not be taken in because of a technical fault. Nothing was judged; please try again in a moment.',
    rejectTitle: 'Document not accepted',
    rej: {
      notPdf: 'Document not accepted: the file is not a readable PDF.',
      encrypted: 'Document not accepted: encrypted documents are not taken.',
      tooManyPages: 'Document not accepted: the document exceeds the page limit of 1000 pages.',
      embeddedFile: 'Document not accepted: the document carries embedded files.',
      launchAction: 'Document not accepted: the document carries actions that start programs.',
      blocked: 'Document not accepted: this document is blocked.',
      para86a: 'Document not accepted: symbols of organisations banned under German law.',
      para86: 'Document not accepted: content of organisations banned under German law.',
      further: 'Document not accepted: the content does not meet the admission criteria.',
      personalData: 'Document not accepted: it contains the name of a private person or a street address. Such personal data is protected.',
      generic: 'Document not accepted.',
    },
  },

  // The labels on the band under a picture on paper (lib/printBand.ts), set in
  // capitals there.
  printBand: {
    steps: 'Steps',
    cfg: 'CFG',
    seed: 'Seed',
    model: 'Model',
  },
  resonaMediaCard: {
    flipToBack: 'Turn the card',
    flipToFront: 'Back to the front',
    motivation: 'Reason',
    motivationMissing: 'No separate reason was given — look at the conversation around it.',
    promptLabel: 'Prompt',
    settingLabel: 'Setting',
    timestamp: 'Generated',
    errorState: 'The generation did not complete. Try again, or change the idea.',
  },
  resonaEntityCard: {
    apparatus: 'Apparatus',
    note: 'Note',
    document: 'Document',
    page: 'Page',
    scenario: 'Teaching scenario',
    scenarioSource: 'Use report V {version}, scenario {scenario}',
    detailLabel: 'Excerpt',
    factsLabel: 'Reference',
    keptHere: 'The full text stays on the external page; this card stores the source link.',
    flipToBack: 'Turn the card',
    flipToFront: 'Back to the front',
    remove: 'Take off the board',
    noteKinds: {
      goal: "Goal",
      milestone: "Milestone",
      tool_choice: "Tool choice",
      discarded: "Discarded option",
      canvas_solution: "Workflow solution",
      note: "Note",
    },
  },
  resonaGraphCard: {
    running: 'Running',
    finished: 'Finished',
    failed: 'Failed',
    starting: 'Setting up the apparatus…',
    apparatus: 'Reason',
    motivationMissing: 'No separate reason was given — look at the conversation around it.',
    summaryLabel: 'Summary',
    nodeCount: '{n} steps',
    startedAt: 'Started',
    finishedAt: 'Finished',
    showMore: 'Show more',
    showLess: 'Show less',
    noResults: 'The apparatus produced no shown output.',
    flipToBack: 'Turn the card',
    flipToFront: 'Back to the front',
    errorState: 'The apparatus did not finish. Try again, or change the idea.',
    connectionLost: 'The connection broke off mid-run — likely a server restart. Finished parts are kept in the workshop records.',
    partial: 'Partial',
    partialRecovered: '{n} of {m} pieces were finished and recovered.',
    errorRendered: 'Finished pieces',
  },
  resonaCompositionCard: {
    badge: 'Image+Sound',
    badgeVideo: 'Video+Sound',
    flipToBack: 'Turn the card',
    flipToFront: 'Back to the front',
    motivation: 'Reason',
    motivationMissing: 'No separate reason was given — look at the conversation around it.',
    composedFrom: 'Composed from',
    roleImage: 'Image',
    roleSound: 'Sound',
    roleVideo: 'Video',
    timestamp: 'Composed',
  },
  // The back of a memo on the Together board (ResonaMemoCardBack.vue): where its
  // text came from and the time it was laid on the surface. "Reply → Note" and
  // "brought along" are the surface's own words (resona.noteReply, resona.broughtAttr).
  resonaMemoCard: {
    flipToBack: 'Turn the card',
    flipToFront: 'Back to the front',
    originLabel: 'Origin',
    originReply: 'Taken from a reply by Together',
    originBrought: 'Brought along onto the surface',
    originMine: 'Written on the surface',
    timeLabel: 'Time',
  },
  llmStatus: {
    active: 'Language model active',
    activeStep: 'Language model active · Step {step}',
    answering: 'Language model answering',
    interrupted: 'Language model connection interrupted',
    profileTooltip: 'Model profile',
    dismissTooltip: 'Dismiss notice',
    phaseConnecting: 'Connecting to language model…',
    phaseThinking: 'Preparing reply…',
    phaseSearching: 'Searching library and scenarios…',
    phaseReadingOne: 'Searching library and reading 1 source…',
    phaseReadingMany: 'Searching library and reading {count} sources…',
    phaseChecking: 'Checking source references…',
    checkingImage: 'Image check',
    phaseCheckingImage: 'Checking uploaded image…',
    draftRestored: 'No response received. The draft was preserved (Enter sends again):',
    // The steps of a chat turn, in the card on the footer's status chip
    // (components/TurnStepList.vue in LlmConnectionStatus.vue,
    // composables/usePromptPhaseText.ts; turns of Together, Contesting, Help).
    // One row per step: a kind, a colon, then what the step
    // looked for or opened. `kinds` name the kind; where a step holds several of
    // one kind the second form is taken. `count` is the word for calls whose
    // object is not shown, which is every call at the levels for children and
    // young people. Queries stand in `quoted`, addresses and titles bare.
    steps: {
      kinds: {
        library: 'Knowledge Library',
        document: 'Document | Documents',
        research: 'Research library',
        webSearch: 'Web search',
        page: 'Web page | Web pages',
        scenarioSearch: 'Scenario search',
        scenario: 'Teaching scenario | Teaching scenarios',
        handbook: 'Handbook',
        place: 'Place | Places',
        modelProfile: 'Model profile | Model profiles',
        perspective: 'Perspective | Perspectives',
        favorites: 'Favorites',
        favorite: 'Favorite | Favorites',
        run: 'Run | Runs',
        upload: 'Upload | Uploads',
        imageAnalysis: 'Image Analysis',
        notes: 'Notes',
        note: 'Note | Notes',
        generation: 'Generation | Generations',
        composition: 'Composition | Compositions',
        apparatus: 'Apparatus',
        apparatusLibrary: 'Apparatus library',
      },
      count: {
        search: '{count} search | {count} searches',
        read: '{count} read',
        view: '{count} viewed',
        ask: '{count} question | {count} questions',
        start: '{count} started',
        request: '{count} requested',
        write: '{count} written',
      },
      quoted: '“{text}”',
      noHits: 'no hits',
      failed: 'failed',
      sourceCheck: 'Source check',
      draftReturned: 'draft returned | draft returned {count} times',
      limitReached: 'Maximum search steps reached',
      notMade: '{count} further call not made | {count} further calls not made',
      computing: 'Language model computing',
      answer: 'Answer',
    },
  },
  trashy: {
    title: 'Help',
    quickGuideTab: 'Quick guide',
    stepsHeading: 'Operation',
    instrumentsHeading: 'Instruments',
    textSmaller: 'Smaller text',
    textLarger: 'Larger text',
    pdfQuickGuide: 'Quick guide (PDF)',
    pdfHandbook: 'Handbook (PDF)',
    placeholder: 'Your question…',
    greeting: 'Hello. This is the help for this platform — ask about the page you are on, or about one of its modes.',
    noPageInfo: 'A description of this page is still to come. Until then, the help answers questions about the platform as a whole.',
    noResponse: 'No response received.',
    thinking: 'One moment...',
    internalInference: 'internal inference',
    sendError: 'Sorry, there was an error sending the message. Please try again.',
    sendTooltip: 'Send message (Enter)',
    closeTooltip: 'Close',
    addressTooltip: 'About this page',
    analysisReflectionLoading: 'Looking at the analysis...',
    analysisReflectionError: 'No reflection could be generated right now. You can still read the analysis above.',
  },
  // --- Lab user/course system (Phase 0). English source only; de/tr/ko/uk/fr/es/he/ar/bg
  //     filled by the i18n-translator agent (see WORK_ORDERS.md). Terminus: "Course". ---
  auth: {
    title: 'Sign in',
    tabEducator: 'Course leader',
    // The tab behind which a device enters the code of its seat. Participants
    // have no sign-in; the codes are for devices, not persons (2026-11-14).
    // German, decided the same day: „Platz“.
    tabParticipant: 'Seat',
    identifier: 'E-mail or username',
    password: 'Password',
    // participants enter with the code of a place (2026-09-23)
    code: 'Code',
    codeUnknown: 'Unknown code. Check the spelling or ask the course leader.',
    courseClosed: 'The course is closed at the moment. The course leader can open access.',
    // 429 of the place login: this address has spent its budget of codes that
    // name no active place (devserver/my_app/lab/login_attempts.py); {n} is
    // the server's wait in seconds. SUPPLIED WORDING, verbatim.
    codeTooManyAttempts: 'Too many unknown codes from this network. Try again in {n} seconds.',
    // 403 `published_password` of the sign-in: a password that earlier
    // versions built into the code (devserver/my_app/lab/auth_service.py),
    // refused for every account (2026-11-15).
    passwordPublished: 'This password stands in the published code of the platform and opens nothing. On the server, devserver/scripts/set_admin_account.py sets a new one.',
    // The row over any page when the sign-in of this device's place has
    // ended while the page stood open (components/PlaceSignInEnded.vue);
    // {n} is the number of the place.
    placeSessionEnded: 'The sign-in of place {n} has ended.',
    placeNotice: 'This workstation processes exclusively device-related session data without personal reference (a device is not assigned to any specific person). Please do not enter names or personal details in prompts. Anonymized data such as prompts, processing steps, and generated media is used at FAU for scientific analyses, publications, and lectures (see {policy}).',
    login: 'Sign in',
    loggingIn: 'Signing in\u2026',
    logout: 'Sign out',
    // An account with a password agrees to the conditions of use with its
    // sign-in (2026-11-15, views/LoginView.vue); the line over the
    // conditions where it has not agreed to the version that stands. {date}
    // is the date of that version.
    termsPending: 'This account has not yet confirmed the usage agreement in the version of {date}.',
    // The button of the sign-in while the conditions stand under the password.
    agreeAndSignIn: 'Agree and sign in',
    // The line over the sign-in after a password was set with a link
    // (views/PasswordLinkView.vue leads here with the account's name filled in).
    passwordSet: 'Password set.',
  },
  account: {
    // The settings of the course leader area
    // (components/LeaderSettings.vue): when the account agreed to which
    // version of the conditions of use. {date} and {time} are the moment,
    // {version} the date of the version.
    termsAgreedAt: 'Agreed on {date} at {time}, version of {version}',
    // Under the conditions: the sentence at the checkbox the account agreed
    // with (usageAgreement.checkbox), quoted.
    termsAgreedSentence: 'Agreed: “{sentence}”',
    // A course leader's password (2026-11-20). passwordSetAt is
    // the gloss under the heading; {date} and {time} are the moment it was
    // last set.
    passwordTitle: 'Password',
    passwordSetAt: 'Last set on {date} at {time}',
    changePassword: 'Change password',
    changingPassword: 'Changing password…',
    passwordChanged: 'Password changed. Every other sign-in of this account has ended.',
    currentPasswordWrong: 'The current password is wrong.',
    passwordChangeFailed: 'The password could not be changed.',
  },
  // What every page that sets a password says (views/PasswordLinkView.vue,
  // components/LeaderSettings.vue; devserver/my_app/lab/password_policy.py, rules of
  // NIST SP 800-63B-4). {minimum}, {maximum} and {length} are numbers of
  // characters.
  password: {
    currentLabel: 'Current password',
    newLabel: 'New password',
    repeatLabel: 'New password (repeated)',
    // Every check of password_policy.py, in one sentence (gloss slot).
    rules: 'At least {minimum} characters, spaces counted; the platform refuses a password that stands in a list of passwords from data breaches or stood in earlier, published versions of its code, that repeats one character or a short group of characters, or that is made of the name or the address of the account or of a name of the platform.',
    mismatch: 'The two entries differ.',
    refused: {
      tooShort: 'The password has {length} characters; at least {minimum} are required.',
      tooLong: 'The password has {length} characters; at most {maximum} are allowed.',
      published: 'This password stood in earlier, published versions of the code of the platform.',
      repetitive: 'The password repeats one character or one short group of characters.',
      context: 'The password is made of the name or the address of the account, or of a name of the platform.',
      blocklisted: 'The password stands in a list of passwords from data breaches.',
    },
    // 503 where the list is missing on the server; the file name stays verbatim.
    blocklistMissing: 'The list of passwords from data breaches is missing on the server, and without it no password is set. The admin installs it with download_password_blocklist.sh.',
    // 429: this network has spent its budget of wrong passwords
    // (devserver/my_app/lab/login_attempts.py), or the account waits after
    // wrong passwords in a row (devserver/my_app/lab/passwords.py); {n} is the
    // server's wait in seconds. Phrased like auth.codeTooManyAttempts.
    tooManyAttempts: 'Too many wrong passwords. Try again in {n} seconds.',
  },
  // The button beside every password field (components/PasswordInput.vue).
  passwordInput: {
    show: 'Show',
    hide: 'Hide',
  },
  // The page behind a link that sets an account's password
  // (views/PasswordLinkView.vue, 2026-11-20). {date} and {time} are a moment.
  passwordLink: {
    title: 'Password',
    account: 'Account: {identifier}',
    // Where the sign-in led here: the admin chose the password before
    // 2026-11-20, or the password rules refuse it by now. The page cannot
    // tell which.
    purposeSignIn: 'The current password of this account was chosen by the admin, or the password rules refuse it. Set a new password; from then on the account signs in with it alone.',
    submit: 'Set password',
    submitting: 'Setting password…',
    loading: 'Loading…',
    loadFailed: 'The link could not be read.',
    setFailed: 'The password could not be set.',
    used: 'This link was used on {date} at {time}.',
    expired: 'This link expired on {date} at {time}.',
    replaced: 'This link was replaced by a newer one.',
    inactive: 'This account is deactivated.',
    // The page takes the link out of its address once read, so a reload
    // finds none (views/PasswordLinkView.vue).
    unknown: 'The link is unknown, or the page was reloaded and no longer contains it.',
    unknownNext: 'Open the link again as it was passed on; if the sign-in led here, sign in again.',
    // Names the admin's tab of the settings (settings.tabs.members) and the
    // admin's button (admin.users.makeNewInvitation).
    askAdmin: 'The admin can create a new invitation in “Member management”.',
    // Hedged: where the admin made a new link meanwhile, the previous
    // password opens nothing.
    signInAgain: 'Sign in again with the previous password; where it still opens the account, the sign-in leads here with a new link.',
    // 429: unknown links cost this network an attempt, as wrong passwords do
    // (devserver/my_app/lab/login_attempts.py); {n} is the wait in seconds.
    tooManyAttempts: 'Too many unknown links or wrong passwords from this network. Try again in {n} seconds.',
    toSignIn: 'Go to the sign-in',
  },
  educator: {
    dashboard: 'Course leader area',
    // The tabs of the area: the courses, and the settings of the account
    // (components/LeaderSettings.vue); the second one is `settings` below.
    courses: 'Courses',
    comingSoon: 'Your courses and interception prompts will appear here soon.',
    // courses
    createCourse: 'Create course',
    newCourseName: 'Course name',
    noCourses: 'No courses yet.',
    safety: 'Safety',
    // The third choice of a course's safety level beside kids and youth: the
    // course runs at the level the administrator set for the installation.
    safetyInstallation: 'admin default',
    togetherProfile: "Together profile",
    togetherProfileOptions: {
      workshop: "Workshop (default)",
      inquiry: "Teaching-research (fixed)",
      inquiry_switchable: "Teaching-research (switchable on Together)",
    },
    togetherProfileShort: {
      inquiry: "Teaching-research",
      inquiry_switchable: "Teaching-research (switchable)",
    },
    togetherProfileHelp: {
      workshop: "Brief process impulses during practical work (2–4 sentences).",
      inquiry: "Orientation for the participants' own inquiries.",
      inquiry_switchable: "Places switch between workshop and teaching-research directly inside the gear menu on Together.",
    },
    settings: 'Settings',
    promptName: 'Course name',
    canViewWorks: 'Allow me to view participants\u2019 works',
    // The visible sign and the spoken announcement (lib/aiSign.ts), in the
    // settings of the account, and the two forms of the sign.
    aiSign: 'Visible and audible AI marking',
    aiSignChip: 'Chip in the picture, bottom right',
    aiSignBand: 'Band below',
    // The band under a picture on paper (components/LeaderSettings.vue): the
    // setting and the parts that have no label of their own elsewhere.
    printBand: 'Band on print sheet and PDF',
    printBandNumbers: 'Steps, CFG, seed',
    printBandDate: 'Date and time',
    highestResolution: 'Highest resolution',
    chooseSeconds: 'Selectable duration for sound and video',
    // places (2026-09-23): one per device, each entered with its code
    places: 'Places',
    placeCount: '{n} place | {n} places',
    placeLabel: 'Place {n}',
    accessOpenUntil: 'Access open until {until}',
    accessClosed: 'Access closed',
    // The dates of a course (views/educator/CourseEditor.vue, 2026-11-21): the
    // course leader requests a date, the admin approves it, and the codes
    // enter the course during an approved date alone.
    dates: 'Dates',
    // Above the dates of an archived course, in place of the form.
    datesArchived: 'The course is archived. It opens on no date, and no date can be requested for it.',
    // A date's time: {from} the start with date and time, {to} the end, with
    // its date only where it ends on another day.
    dateRange: '{from} to {to}',
    // The state of a date, in a chip of its row and in the list of the other
    // courses' dates.
    dateState: {
      requested: 'requested',
      approved: 'approved',
      declined: 'declined',
    },
    // After a declined date: the reason the admin gave.
    dateReason: 'Reason: {reason}',
    dateStart: 'Start',
    dateEnd: 'End',
    requestDate: 'Request date',
    // In the row of an approved date that has not begun: gives it up.
    cancelDate: 'Cancel',
    // In the row of a request the admin has not answered: takes it back.
    withdrawDate: 'Withdraw',
    // In the row of the running date: ends it at once, without the admin.
    closeAccess: 'End access',
    // The box under the form: the approved and requested dates of the other
    // courses, as times without the course and its leader.
    busy: 'Taken',
    busyGloss: '(dates of other courses, without names)',
    // In the box, while no other course has a date ahead.
    busyNone: 'No other course has a date.',
    // Under the list of taken dates, while the times in the form overlap one
    // of them; {from} and {to} the overlapping span.
    dateClash: {
      approved: 'The new date overlaps an approved date from {from} to {to}.',
      requested: 'The new date overlaps a requested date from {from} to {to}.',
    },
    dateClashAdminDecides: 'The admin decides.',
    // Under the form, while its times overlap an approved date of this course:
    // the approval of the new date replaces that one. {when} its time.
    dateReplaces: 'Once approved, the new date replaces the approved date {when}.',
    dateEndBeforeStart: 'The end has to lie after the start.',
    dateEndPast: 'The end has to lie ahead.',
    // Recurring dates (2026-11-23): the fields above the form choose one date
    // or a series, requested at once from a start date, an end date, a start
    // time, an end time and the days of the week; the admin decides the
    // series together.
    dateKind: {
      single: 'Single date',
      series: 'Recurring dates',
    },
    seriesStartDate: 'Start date',
    seriesEndDate: 'End date',
    seriesStartTime: 'Start time',
    seriesEndTime: 'End time',
    // Above the fields of the days of the week, named in the page's language.
    seriesWeekdays: 'Weekdays',
    // Under the fields while the series holds dates: {n} how many, {first}
    // and {last} the times of the first and the last.
    seriesPreview: '{n} date: {first} | {n} dates, the first {first}, the last {last}',
    seriesNone: 'The series holds no date that lies ahead.',
    seriesEndDateBeforeStart: 'The end date has to lie on or after the start date.',
    seriesEndTimeBeforeStart: 'The end time has to lie after the start time.',
    // {n} how many more dates the course takes ahead (at most 100 in all).
    seriesTooMany: 'The series holds more dates than fit: the course takes {n} more date ahead. | The series holds more dates than fit: the course takes {n} more dates ahead.',
    requestSeries: 'Request dates',
    // As dateClash, for a date of the series; {from} and {to} with their dates.
    seriesClash: {
      approved: 'A date of the series overlaps an approved date from {from} to {to}.',
      requested: 'A date of the series overlaps a requested date from {from} to {to}.',
    },
    seriesReplaces: 'Once approved, a date of the series replaces the approved date {when}.',
    // The checkbox under the form, in the row of a date that has not begun,
    // and in the head of a series. On by default.
    autostart: 'Autostart',
    autostartGloss: 'An approved date with autostart opens the course at its start; one without it opens the course once “Open access” is clicked in its row during the date.',
    // In the row of an approved date without autostart, during its time.
    openAccess: 'Open access',
    // The head of a series in the list of dates; its dates stand under it.
    seriesHead: 'Series of {n} date | Series of {n} dates',
    // In the head of a series: takes back its requests and its approved dates
    // that have not begun.
    withdrawSeries: 'Withdraw series',
    // {n} how many dates of the series the withdrawal takes back.
    withdrawSeriesConfirm: 'Withdraw {n} date of this series? | Withdraw {n} dates of this series?',
    // The course card of the dashboard (views/educator/EducatorDashboard.vue).
    // The approved date that runs, or else the next one.
    nextDate: 'Next date: {when}',
    datesRequested: '{n} date requested | {n} dates requested',
    // The dates ahead that the admin declined or took back; the reason is on
    // the course page.
    datesDeclined: '{n} date declined | {n} dates declined',
    noApprovedDate: 'No date approved',
    deviceCount: 'Number of devices',
    makeCodes: 'Generate codes',
    codeIssued: 'Code from {when}',
    // In the row of a place on the course page (views/educator/CourseEditor.vue,
    // 2026-11-22), where the code stands: the place has a code, and the server
    // holds only its checksum until a restart recovers the code from it
    // (lab/db.py `_recover_place_codes`).
    codeOnlyChecksum: 'The platform stores only a checksum of this code.',
    // In the same place (2026-11-22): the code of the place was being
    // replaced, the server gave no answer, and the course page could not read
    // the course since; the place may have a new code.
    codeNotRead: 'The page could not read this code. Reload the page.',
    replaceCode: 'Replace code',
    makeCode: 'Generate code',
    // The row over the course page before a place's code is replaced
    // (views/educator/CourseEditor.vue); {n} is the number of the place.
    replaceCodeConfirm: 'Place {n} gets a new code. A device signed in with the old one is signed out.',
    // Under the list of places (views/educator/CourseEditor.vue, 2026-11-14):
    // every place gets a new code at once and keeps what it saved.
    replaceAllCodes: 'Replace all codes',
    // The row over the course page before every code is replaced; {n} is the
    // number of places. Two forms: one place, then several.
    replaceAllCodesConfirm: 'The place gets a new code. A device signed in with the old code is signed out. | All {n} places get new codes. Every device signed in with an old code is signed out.',
    copy: 'Copy',
    copied: 'Copied',
    print: 'Print',
    // Beside Copy and Print under the list of places: every code of the
    // course, full screen for a projector (components/PlaceCodesBoard.vue,
    // 2026-11-14; under the list since 2026-11-22).
    fullscreen: 'Fullscreen',
    placesHelp: 'For each place the platform stores a number and a code. The institution itself records which person uses which device, on paper or on the course leader\u2019s computer.',
    slipSignIn: 'Sign in at {address}',
    placesStatus: 'The server answered with status {status}.',
    placesNoAnswer: 'The server gave no answer.',
    copyFailed: 'The browser gave no access to the clipboard. Select the code and copy it by hand. | The browser gave no access to the clipboard. Select the codes and copy them by hand.',
    clipboardHttpsOnly: 'The browser offers its clipboard over secure connections only, and this page is served over plain HTTP. Select the code and copy it by hand. | The browser offers its clipboard over secure connections only, and this page is served over plain HTTP. Select the codes and copy them by hand.',
    printBlocked: 'The browser blocked the print window. Allow pop-ups for this page, then click \u201cPrint\u201d again.',
    palette: 'Perspectives in this course',
    paletteHelp:
      'While this list holds at least one given perspective, the course offers those and no others. Turn an entry off to withhold it without losing its place.',
    paletteEmptyHelp:
      'Empty: the course offers every given perspective. Add one to narrow the choice to what you put here.',
    paletteAdd: 'Add',
    paletteAddPreset: 'a given perspective…',
    paletteAddKept: 'one you saved…',
    paletteKeptHelp:
      'Only a perspective you saved AND published can go into a course. Saved perspectives are curated here but are not offered in the chooser yet.',
    paletteUp: 'one place up',
    paletteDown: 'one place down',
    paletteToggle: 'show or withhold',
    paletteFailed: 'That change was not saved. The list has been read again.',
    // danger zone / delete course
    dangerZone: 'Danger zone',
    deleteCourse: 'Delete course\u2026',
    deleteCourseHelp: 'Permanently deletes this course and its data. This cannot be undone.',
    deleteCourseTitle: 'Delete \u201c{name}\u201d?',
    deleteCourseWarning: 'This will permanently delete the course and cascade to its data.',
    impactParticipants: '{n} place removed | {n} places removed',
    impactWorks: '{n} work(s) created in this course will be deleted',
    deleteCourseDsgvo: 'GDPR notice: works of minors will be deleted. Make sure any required exports have been provided to participants beforehand.',
    deleteCoursePresetsSafe: 'Preset originals are never touched and remain available.',
    deleteConfirmPrompt: 'Type the course name \u201c{name}\u201d to confirm:',
    deleteCourseConfirm: 'Delete course permanently',
  },
  // The admin's tabs of the settings (2026-11-22): the accounts of the course
  // leaders (components/MemberManagementTab.vue) and their date requests
  // (components/SchedulingTab.vue).
  admin: {
    users: {
      subtitle: 'Create and manage course-leader (educator) accounts. Educators are admin-created \u2014 there is no self-signup. Educators create the seats of their courses themselves.',
      createEducator: 'Create course-leader account',
      email: 'E-mail',
      displayName: 'Display name (optional)',
      // Gloss under the display name: the account gets the address as its
      // name where the field stays empty (admin_users_routes.py).
      displayNameHint: 'Shown in the list and in “Course leader area”. Empty: the e-mail address.',
      create: 'Create account',
      creating: 'Creating\u2026',
      // Gloss under the button (2026-11-21, devserver/my_app/lab/passwords.py):
      // the admin chooses no password, and the platform sends no mail. 7 days
      // is INVITATION_LIFETIME there, for an account that never had a
      // password.
      invitationHint: 'The platform creates an invitation with a link with which the course leader sets their password. Copy the invitation text and send it yourself, for example by e-mail. The link works once and for 7 days; the text can be copied while the invitation is open, until this page is left or reloaded.',
      emailTaken: 'An account with this e-mail address exists already.',
      loadFailed: 'The list could not be loaded.',
      createFailed: 'The account could not be created.',
      invitationFailed: 'The invitation could not be created.',
      // Where the browser cannot write the end of the invitation as a date,
      // a time and a time zone; the text is copied only whole.
      invitationTextFailed: 'The invitation text could not be assembled: the end of the invitation is unreadable.',
      // The server's refusals of a new invitation (admin_users_routes.py).
      invitationOnlyForCourseLeaders: 'Invitations are created only for course-leader accounts.',
      invitationAccountInactive: 'The account is deactivated. Activate it first, then create a new invitation.',
      // The page's token against cross-site requests is older than the
      // sign-in of this browser, even after asking again.
      signInChanged: 'The sign-in of this browser changed meanwhile. Reload the page.',
      updateFailed: 'The account could not be changed.',
      deleteFailed: 'The account could not be deleted.',
      deleteConfirm: 'Delete the account of {who}? This cannot be undone.',
      educators: 'Course leaders',
      loading: 'Loading\u2026',
      noEducators: 'No course-leader accounts yet.',
      colName: 'Name',
      colEmail: 'E-mail',
      colStatus: 'Status',
      colActions: 'Actions',
      active: 'active',
      inactive: 'inactive',
      activate: 'Activate',
      deactivate: 'Deactivate',
      delete: 'Delete',
      // What an account's password is now, after "active" in the status
      // column. {date} and {time} are a moment.
      passwordSetAt: 'password set on {date}',
      passwordSet: 'password set',
      passwordChosen: 'password chosen by the admin; the next sign-in asks for a new one',
      // The course leader set the password with the invitation and has not
      // changed it since (passwords.password_state, `accepted`).
      invitationAcceptedAt: 'invitation accepted on {date}, {time}',
      invitationOpenUntil: 'invitation open until {date}, {time}',
      invitationExpiredAt: 'invitation expired on {date}, {time}',
      passwordDisabledAt: 'password locked on {date} after 100 wrong entries in a row',
      passwordNone: 'no password',
      // The button copies the whole invitation text with the link in it
      // (project lead, 2026-11-21: „Copy einladungstext“).
      copyInvitation: 'Copy invitation text',
      copied: 'Copied.',
      // {cause} is the browser's own reason; the invitation text follows in
      // a field.
      copyRefused: 'The browser refused to copy ({cause}). The invitation text:',
      clipboardMissing: 'this page has no access to the clipboard',
      newInvitation: 'New invitation',
      makeNewInvitation: 'Create new invitation',
      // The question before a new invitation; {who} is the account's address.
      newInvitationConfirmPassword: 'Create a new invitation for {who}? The current password stops working, and every sign-in of this account ends.',
      newInvitationConfirmLink: 'Create a new invitation for {who}? The current invitation stops working.',
      // Where nothing stops working: the invitation expired, the password is
      // locked, or there is none.
      newInvitationConfirm: 'Create a new invitation for {who}?',
      // The line under the row while the page holds the invitation: the
      // platform sends no mail (2026-11-21).
      invitationCreated: 'Account created. Copy the invitation text and send it yourself, for example by e-mail.',
      invitationRenewed: 'New invitation created. Copy the invitation text and send it yourself, for example by e-mail.',
      // The text "Copy invitation text" copies (2026-11-21). {link} is the
      // address that sets the password; {date}, {time} and {zone} its end in
      // the admin's time zone, which a new invitation, a deactivation or a
      // change of role brings forward (hence "at the latest"); {signIn} the
      // sign-in page of this installation, opening on the course leaders'
      // tab. The first for an account that never had a password, the second
      // for any other: its password was taken, by this invitation or before.
      invitationText: 'Hello,\n\na course-leader account has been set up for you on the UCDCAE AI LAB. With this link you set your password:\n{link}\n\nThe link works once, until {date}, {time} ({zone}) at the latest. Once the password is set, sign in at {signIn} with your e-mail address and this password.',
      invitationTextRenewal: 'Hello,\n\na new invitation has been created for your course-leader account on the UCDCAE AI LAB. With this link you set a new password:\n{link}\n\nThe link works once, until {date}, {time} ({zone}) at the latest. Your previous password has been revoked. Once the new password is set, sign in at {signIn} with your e-mail address and the new password.',
    },
    // The admin approves the dates of the courses in the settings, tab
    // "Scheduling" (components/SchedulingTab.vue; until 2026-11-22 above the
    // course cards of the course overview, then in the admin area).
    courseDates: {
      requests: 'Date requests',
      approved: 'Approved dates',
      // {name} the account of the course leader.
      leader: 'Course leader: {name}',
      requestedAt: 'requested on {when}',
      noOverlap: 'No overlap.',
      // {from} and {to} the overlapping span; {course} the other course,
      // {leaders} its course leader, {state} the state of its date in the
      // words of educator.dateState, {when} that date's time.
      overlap: 'Overlap from {from} to {to} with \u201c{course}\u201d ({leaders}), {state}, {when}.',
      // The same for a course without a leader account.
      overlapNoLeader: 'Overlap from {from} to {to} with \u201c{course}\u201d, {state}, {when}.',
      // {when} an approved date of the same course that approving the request
      // replaces; it goes with the approval.
      replaces: 'Replaces the approved date {when}.',
      // Under the heading, while no request waits.
      noRequests: 'No request waits.',
      approve: 'Approve',
      reasonPlaceholder: 'Reason (seen by the course leader)',
      decline: 'Decline',
      // On the card of recurring dates a course leader asked for together
      // (2026-11-23): decide every date of the series that waits. "Decline"
      // in the row of one of its dates declines that one alone.
      approveSeries: 'Approve series',
      declineSeries: 'Decline series',
      revoke: 'Revoke approval',
      loadFailed: 'The date requests could not be loaded.',
      decideFailed: 'The decision could not be sent.',
    },
  },
  platformVoice: {
    askTitle: 'Pose a question',
    placeholder: 'Type your question…',
    thinking: 'an answer is coming…',
    error: 'No answer arrived — the chat service did not respond. Try again.',
  },
  // Live text (views/live_text.vue): a language model writes while its
  // temperature, axes and pace are played. Reached by its address only.
  liveText: {
    modeLabel: 'Mode',
    modeInjection: 'Prompt injection',
    modeVector: 'Vector manipulation',
    promptPlaceholder: 'The beginning of the text, or what it is about',
    axesLabel: 'Axes',
    wordLabel: 'Axis word',
    wordPlaceholder: 'e.g. anger',
    addAxis: 'Add axis',
    removeAxis: 'Remove axis',
    tempoLabel: 'Tempo',
    tempoValue: '{v} tokens/s',
    tempoUnpaced: 'Unpaced',
    start: 'Start',
    stop: 'Stop',
    textLabel: 'Text',
    connectionLost: 'Connection lost',
    // The Dahl machine (views/live_text_dahl.vue), after Roald Dahl's story
    // "The Great Automatic Grammatizator" (1953). The button words are Dahl's.
    dahl: {
      primaryLabel: 'Kind of novel',
      themeLabel: 'Theme',
      styleLabel: 'Style',
      charactersLabel: 'Characters',
      chaptersLabel: 'Chapters',
      obscureLabel: 'Obscure word',
      obscureOn: 'At least one',
      authorLabel: 'Author',
      authorPlaceholder: 'Name on the manuscript',
      byline: 'by {name}',
      buttons: {
        historical: 'historical',
        satirical: 'satirical',
        philosophical: 'philosophical',
        political: 'political',
        romantic: 'romantic',
        humorous: 'humorous',
        straight: 'straight',
        army_life: 'army life',
        pioneer_days: 'pioneer days',
        civil_war: 'civil war',
        world_war: 'world war',
        wild_west: 'wild west',
        country_life: 'country life',
        childhood_memories: 'childhood memories',
        seafaring: 'seafaring',
        sea_bottom: 'the sea bottom',
        classical: 'classical',
        whimsical: 'whimsical',
        hemingway: 'Hemingway',
        faulkner: 'Faulkner',
        joyce: 'Joyce',
        feminine: 'feminine',
      },
      characters: {
        men: 'Men',
        women: 'Women',
        children: 'Children',
      },
      stopsLabel: 'Stops',
      passionLabel: 'Passion',
      intensity: 'Intensity',
      percentage: 'Percentage',
      chapterCounter: 'Chapter counter',
      paceIndicator: 'Pace',
      paceValue: '{v} words/s',
      passionGauge: 'Passion',
      sheetN: 'Sheet {n}',
      currentSheet: 'Current sheet',
      basketLabel: 'Basket',
      midiLabel: 'MIDI',
      midiLearn: 'Learn',
      midiMove: 'Move a control',
      midiForget: 'Remove',
      midiCC: 'CC {n}',
    },
  },
  // `help` is the accessible name and the tooltip of the help icon in the
  // header (App.vue).
  figure: {
    advice: 'Advice',
    contest: 'Contest',
    help: 'Help',
  },
  feedback: {
    menuItem: 'Feedback',
    title: 'Feedback',
    intro: 'Bug reports, usage questions, and ideas for the platform go directly to the operations team.',
    categoryLabel: 'Category',
    categories: {
      bug: 'Bug',
      usage: 'Usage',
      idea: 'Idea',
    },
    messageLabel: 'Description',
    messagePlaceholder: 'Describe the issue, question, or idea. Do not include personal names of participants.',
    charCount: '{used} / {max}',
    screenshotLabel: 'Screenshot (optional)',
    screenshotHint: 'PNG, JPG, or WEBP up to 8 MB.',
    screenshotChoose: 'Choose image',
    screenshotRemove: 'Remove image',
    screenshotTooLarge: 'The file exceeds the 8 MB limit.',
    screenshotInvalidType: 'Only PNG, JPG, or WEBP files are accepted.',
    contextSummary: 'Attached diagnostic context',
    contextFields: {
      path: 'Path',
      viewType: 'View',
      safetyLevel: 'Safety level',
      activeModels: 'Models',
      lastRunId: 'Last run ID',
      viewport: 'Viewport',
      locale: 'Language',
      userAgent: 'Browser',
      timestamp: 'Timestamp',
    },
    submit: 'Send feedback',
    submitting: 'Sending…',
    sentTitle: 'Feedback saved',
    sentBody: 'Report #{id} has been recorded.',
    sendAnother: 'Send another report',
    close: 'Close',
    submitFailed: 'The feedback report could not be saved.',
    admin: {
      title: 'Feedback reports',
      help: 'Course-leader feedback reports for triage, status tracking, and linking to sanitized development issues.',
      refresh: 'Refresh',
      loading: 'Loading reports…',
      loadFailed: 'Reports could not be loaded.',
      empty: 'No reports in this view.',
      filterAll: 'All',
      statusLabel: 'Status',
      statuses: {
        open: 'Open',
        triaged: 'Triaged',
        issue_created: 'Issue created',
        resolved: 'Resolved',
      },
      reporter: 'Course leader',
      reporterRemoved: 'Deleted account',
      course: 'Course',
      ownUse: 'Own use',
      screenshotOpen: 'Open screenshot',
      githubIssueLabel: 'GitHub issue URL',
      githubIssuePlaceholder: 'https://github.com/…/issues/…',
      openIssue: 'Open issue',
      noteLabel: 'Internal note',
      notePlaceholder: 'Assessment, follow-up, or reference…',
      save: 'Save',
      saving: 'Saving…',
      saved: 'Saved.',
      saveFailed: 'The update could not be saved.',
      invalidIssueUrl: 'Invalid GitHub issue URL.',
    },
  },
}

/**
 * What a click on a column of the model matrix writes into the role fields of
 * the configuration page (SettingsView.handleMatrixPresetApply).
 *
 * Every role the column names gets the column's model. Every role the column
 * leaves empty is emptied too: a role left standing from the previous column
 * would keep sending its requests to a service the new column does not name
 * (a Mistral knowledge model under the OpenRouter column, a whole column of
 * models under the empty AWS Bedrock column). The image analysis model is the
 * exception: it runs on this machine whatever the column, and the merged
 * preset takes it from the GPU tier, so a column without one leaves it as it
 * is.
 */

/** The role whose model runs on this machine whatever the column. */
const KEPT_WHEN_ABSENT = 'IMAGE_ANALYSIS_MODEL'

/** The value each role field takes when a column is applied, for every role
 *  the column changes. A role missing from the result stays as it is. */
export function columnRoleValues(
  models: Record<string, string | undefined> | null | undefined,
  roles: readonly string[],
): Record<string, string> {
  const values: Record<string, string> = {}
  for (const role of roles) {
    const model = models?.[role]
    if (model) values[role] = model
    else if (role !== KEPT_WHEN_ABSENT) values[role] = ''
  }
  return values
}

export interface LlmStatusInfo {
  text: string
  retry: boolean
}

/** Plain-language meaning of the backend's llm_status code. */
export function llmStatusInfo(code: string): LlmStatusInfo {
  switch (code) {
    case 'ok':
      return { text: 'Every sentence below was written by the local model and passed the checks against your text.', retry: false }
    case 'partial':
      return { text: 'Some sentences were written by the local model. The rest use standard wording because they did not pass the checks.', retry: true }
    case 'rejected_by_validation':
      return { text: "The local model's sentences did not pass the checks against your text, so standard wording is shown.", retry: true }
    case 'ollama_unavailable':
      return { text: 'Ollama is not running, so standard wording is shown. Start Ollama and try again if you want model-written text.', retry: true }
    case 'ollama_timeout':
      return { text: 'The local model took too long to answer, so standard wording is shown.', retry: true }
    case 'ollama_model_missing':
      return { text: 'The model qwen2.5:3b-instruct is not installed in Ollama, so standard wording is shown.', retry: false }
    case 'invalid_output':
      return { text: 'The local model returned output the app could not use, so standard wording is shown.', retry: true }
    case 'ollama_error':
      return { text: 'Ollama reported an error, so standard wording is shown.', retry: true }
    case 'skipped_no_evidence':
      return { text: 'No specific phrases were highlighted, so there was nothing for the local model to explain.', retry: false }
    case 'skipped_insufficient_information':
      return { text: 'There is not enough text for a model assessment, so the local model was not used.', retry: false }
    default:
      return { text: 'Standard wording is shown.', retry: false }
  }
}

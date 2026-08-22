type ProviderConfig = {
  provider?: string;
  config?: {
    model?: string;
    api_key?: string;
    llm_base_url?: string;
    [key: string]: string | undefined;
  };
};

const BASE_URL_KEYS: Record<string, string> = {
  openai: "openai_base_url",
  openai_structured: "openai_base_url",
  anthropic: "anthropic_base_url",
  deepseek: "deepseek_base_url",
  xai: "xai_base_url",
  ollama: "ollama_base_url",
  vllm: "vllm_base_url",
  lmstudio: "lmstudio_base_url",
  sarvam: "sarvam_base_url",
  minimax: "minimax_base_url",
};

export const supportsLlmBaseUrl = (provider?: string): boolean =>
  Boolean(provider && BASE_URL_KEYS[provider]);

export type EffectiveConfig = {
  llm?: ProviderConfig;
  embedder?: ProviderConfig;
};

export const getEffectiveConfig = (data: unknown): EffectiveConfig | null => {
  if (!data || typeof data !== "object") {
    return null;
  }

  const record = data as Record<string, unknown>;
  return (
    (record.effective_config as EffectiveConfig) ||
    (record.config as EffectiveConfig) ||
    (record as EffectiveConfig)
  );
};

export const buildProviderConfig = ({
  provider,
  model,
  apiKey,
  baseUrl,
}: {
  provider: string;
  model: string;
  apiKey?: string;
  baseUrl?: string;
}) => {
  if (!provider) {
    return undefined;
  }

  const config: NonNullable<ProviderConfig["config"]> = {
    model: model || undefined,
    api_key: apiKey === REDACTED_PLACEHOLDER ? undefined : apiKey || undefined,
  };

  if (supportsLlmBaseUrl(provider)) {
    config.llm_base_url = baseUrl || undefined;
  }

  return {
    provider,
    config,
  };
};

export const REDACTED_PLACEHOLDER = "[redacted]";

export const getLlmBaseUrl = (llm?: ProviderConfig): string => {
  if (!llm?.config) return "";
  const key = BASE_URL_KEYS[llm.provider ?? ""];
  return (key ? llm.config[key] : undefined) ?? "";
};

export function assetURL(key, fallback) {
  const assets = globalThis.document?.getElementById('frank-vocabulary')?.dataset;
  return new URL(assets?.[key] ?? fallback, import.meta.url);
}

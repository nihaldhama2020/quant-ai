export function splitSymbol(symbol) {
  if (!symbol || typeof symbol !== 'string') {
    throw new Error('Symbol must be a non-empty string');
  }
  const parts = symbol.trim().toUpperCase().split('/');
  if (parts.length !== 2 || !parts[0] || !parts[1]) {
    throw new Error(`Invalid symbol format: ${symbol}`);
  }
  return { base: parts[0], quote: parts[1] };
}

export function buildSymbolPath(prefix, symbol, suffix = '') {
  const { base, quote } = splitSymbol(symbol);
  return `${prefix}/${encodeURIComponent(base)}/${encodeURIComponent(quote)}${suffix}`;
}

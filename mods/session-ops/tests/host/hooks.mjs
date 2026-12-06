const HOST = new Set(["gpui-kit", "gpui-base", "gpui-shell", "herdr"]);

export async function resolve(specifier, context, next) {
  if (HOST.has(specifier)) return { url: new URL("./stub.mjs", import.meta.url).href, shortCircuit: true };
  return next(specifier, context);
}

// Petits utilitaires d'interface (DOM).
export function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'text') node.textContent = v;
    else if (k === 'html') node.innerHTML = v;
    else if (k === 'style' && typeof v === 'object') Object.assign(node.style, v);
    else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
    else node.setAttribute(k, v === true ? '' : v);
  }
  for (const c of [].concat(children)) if (c !== null && c !== undefined && c !== false) node.append(c.nodeType ? c : document.createTextNode(String(c)));
  return node;
}
export const clear = (node) => { while (node.firstChild) node.removeChild(node.firstChild); return node; };
export const kbd = (label) => el('span', { class: 'kbd', text: label });
export const fmtMoney = (n) => `${Math.round(n).toLocaleString('fr-FR')} cr`;
export const fmtDist = (m) => (m >= 1000 ? `${(m / 1000).toFixed(1).replace('.', ',')} km` : `${Math.round(m)} m`);

// Charge une feuille de style du jeu une seule fois (chaque module d'interface apporte la sienne).
export function useStyle(href) {
  if (document.querySelector(`link[data-wh="${href}"]`)) return;
  document.head.append(el('link', { rel: 'stylesheet', href, 'data-wh': href }));
}

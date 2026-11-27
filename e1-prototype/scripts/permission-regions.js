// Runs in a BookStack entity Permissions page. Returns, for each role row, its bounding box and the
// state of its View, Create, Update and Delete boxes, in screenshot pixels (CSS pixels times the
// device pixel ratio), plus whether "Everyone Else" inherits the defaults.
(() => {
  const dpr = window.devicePixelRatio || 1;
  const box = (el) => {
    const r = el.getBoundingClientRect();
    return { x: Math.round((r.left + scrollX) * dpr), y: Math.round((r.top + scrollY) * dpr), w: Math.round(r.width * dpr), h: Math.round(r.height * dpr) };
  };
  const inputs = [...document.querySelectorAll('input[type=checkbox][name^="permissions["]')];
  const roleIds = [...new Set(inputs.map((i) => i.name.match(/^permissions\[(\d+)\]/)[1]))];
  const rows = roleIds.map((id) => {
    const mine = inputs.filter((i) => i.name.startsWith(`permissions[${id}]`));
    let row = mine[0];
    while (row && !mine.every((i) => row.contains(i))) row = row.parentElement;
    while (row && !row.querySelector('.text-large')) row = row.parentElement;
    const actions = {};
    for (const i of mine) {
      const m = i.name.match(/\[(view|create|update|delete)\]$/);
      if (m) actions[m[1]] = { checked: i.checked, disabled: i.disabled, region: box(i.closest('label') || i) };
    }
    return {
      role_id: Number(id),
      role: row ? (row.innerText.split('\n').map((s) => s.trim()).filter(Boolean)[0] ?? null) : null,
      region: row ? box(row) : null,
      actions,
    };
  });
  const inherit = document.querySelector('input[name="entity-permissions-inherit"]');
  return { url: location.pathname, dpr, everyone_else_inherits: inherit ? inherit.checked : null, rows };
})()

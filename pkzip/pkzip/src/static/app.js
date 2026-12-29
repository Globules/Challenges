(() => {
  const input = document.querySelector('#archive-search');
  const rows = [...document.querySelectorAll('.archive-row')];
  const empty = document.querySelector('#empty-state');
  if (!input || !rows.length) return;

  const filter = () => {
    const q = input.value.trim().toLowerCase();
    let visible = 0;
    for (const row of rows) {
      const show = !q || row.dataset.search.includes(q);
      row.hidden = !show;
      if (show) visible += 1;
    }
    if (empty) empty.hidden = visible !== 0;
  };

  input.addEventListener('input', filter);
})();

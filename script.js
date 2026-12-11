// Theme toggle: follows the system until the reader chooses.
(function () {
  var root = document.documentElement;
  var button = document.querySelector('.theme-toggle');
  if (!button) return;
  button.addEventListener('click', function () {
    var dark = root.dataset.theme
      ? root.dataset.theme === 'dark'
      : window.matchMedia('(prefers-color-scheme: dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch (e) {}
  });
})();

// Shelf: show a book's card while its spine is hovered or focused.
(function () {
  var card = document.querySelector('.card');
  var spines = document.querySelectorAll('.spine');
  if (!card || !spines.length) return;
  var fields = {
    meta: card.querySelector('.card-meta'),
    title: card.querySelector('.card-title'),
    author: card.querySelector('.card-author'),
    thesis: card.querySelector('.card-thesis')
  };
  function show(spine) {
    spines.forEach(function (s) { s.classList.toggle('is-active', s === spine); });
    Object.keys(fields).forEach(function (k) { fields[k].textContent = spine.dataset[k]; });
  }
  spines.forEach(function (spine) {
    spine.addEventListener('mouseenter', function () { show(spine); });
    spine.addEventListener('focus', function () { show(spine); });
  });
  card.hidden = false;
  show(spines[0]);
})();

// Runs synchronously before first paint: restores the last computed Material
// palette so a new tab never flashes default colors while settings load.
(function () {
  try {
    var cache = JSON.parse(localStorage.getItem('my:themeCache') || 'null');
    if (!cache) return;
    var root = document.documentElement;
    for (var k in cache.vars) root.style.setProperty(k, cache.vars[k]);
    root.dataset.theme = cache.dark ? 'dark' : 'light';
    root.style.colorScheme = cache.dark ? 'dark' : 'light';
    root.dataset.bg = cache.bg || 'gradient';
  } catch (e) {}
})();

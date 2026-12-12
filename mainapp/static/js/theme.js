// Light/Dark theme toggle for Smart Build Hub.
// The initial theme is applied by a tiny inline script in <head> (see
// base.html) so there is no flash of the wrong theme on page load. This
// file only wires up the toggle button(s) once the DOM is ready.
(function () {
  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('sbh-theme', theme);
    } catch (e) {
      /* localStorage unavailable (private browsing etc.) - theme just
         won't persist across pages, which is fine. */
    }
  }

  function currentTheme() {
    return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  document.addEventListener('DOMContentLoaded', function () {
    var buttons = document.querySelectorAll('.theme-toggle-btn');
    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyTheme(currentTheme() === 'dark' ? 'light' : 'dark');
      });
    });
  });
})();

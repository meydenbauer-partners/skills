/* client-playbook-site: tabs (ARIA, arrow keys, #hash deep links, data-tab account links), scroll reveals,
   and pausing the trellis animation offscreen. Panels are visible without JS; this script hides the inactive ones. */
(function () {
  document.documentElement.classList.add('js');
  var tabs = [].slice.call(document.querySelectorAll('[role=tab]'));
  function select(key, focus) {
    tabs.forEach(function (t) {
      var on = t.id === 'tab-' + key;
      t.setAttribute('aria-selected', on);
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
      if (on && focus) t.focus();
    });
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () {
      var key = t.id.slice(4);
      select(key);
      history.replaceState(null, '', '#' + key);
    });
    t.addEventListener('keydown', function (e) {
      var n = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (e.key === 'Home') n = -i; else if (e.key === 'End') n = tabs.length - 1 - i;
      if (!n) return;
      e.preventDefault();
      var next = tabs[(i + n + tabs.length) % tabs.length];
      select(next.id.slice(4), true);
    });
  });
  function fromHash() {
    var key = location.hash.slice(1);
    if (document.getElementById('tab-' + key)) {
      select(key);
      document.getElementById('workflows').scrollIntoView();
    }
  }
  document.querySelectorAll('[data-tab]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      select(a.dataset.tab);
      history.replaceState(null, '', '#' + a.dataset.tab);
      document.getElementById('workflows').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    });
  });
  if (tabs.length) select(tabs[0].id.slice(4));
  window.addEventListener('hashchange', fromHash);
  fromHash();

  if (!('IntersectionObserver' in window)) {
    document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('in'); });
    document.querySelectorAll('.pattern,.cellar').forEach(function (el) { el.classList.add('on'); });
    return;
  }
  var reveal = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.classList.add('in'); reveal.unobserve(en.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach(function (el) { reveal.observe(el); });
  var play = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { en.target.classList.toggle('on', en.isIntersecting); });
  });
  document.querySelectorAll('.pattern,.cellar').forEach(function (el) { play.observe(el); });
})();

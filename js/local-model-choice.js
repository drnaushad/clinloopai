/* Session-only UI preference. Never connect, fetch a model or start inference. */
(function () {
  'use strict';
  const select = document.querySelector('select[data-local-models]');
  const mode = document.getElementById('mode');
  const preferred = 'medllama2:latest';
  const choices = new Map();
  let first, language, placeholder;
  function update() {
    const normal = select.options[0];
    if (first !== normal) {
      choices.clear();
      first = normal;
      language = placeholder = null;
    }
    // A connection or generation in progress owns its selection until it finishes.
    if (!first || !first.value || select.disabled || (mode && mode.value !== 'local')) return;
    const lang = document.documentElement.lang.startsWith('ko') ? 'ko' : 'en';
    if (lang === language) return;
    const previous = language;
    language = lang;
    const value = choices.get(lang) || preferred;
    const before = select.value;
    if (placeholder) { placeholder.remove(); placeholder = null; }
    select.value = value;
    if (!select.value) {
      placeholder = new Option(lang === 'ko'
        ? 'MedLlama 2 사용 불가 · 다른 모델을 선택하세요'
        : 'MedLlama 2 unavailable · Choose another model', '');
      placeholder.disabled = true;
      select.add(placeholder);
      select.value = '';
    }
    if (previous && select.value !== before) select.dispatchEvent(new Event('change'));
    else select.dispatchEvent(new Event('modelready'));
  }
  select.addEventListener('change', () => {
    if (language && select.value) choices.set(language, select.value);
  });
  const observer = new MutationObserver(update);
  observer.observe(select, {childList: true, attributes: true, attributeFilter: ['disabled']});
  observer.observe(document.documentElement, {attributes: true, attributeFilter: ['lang']});
  update();
})();

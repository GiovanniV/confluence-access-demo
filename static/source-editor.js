'use strict';
document.querySelectorAll('[data-editor-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const helper = button.closest('.editor-helper');
    const input = helper.querySelector('input');
    const status = helper.querySelector('[role="status"]');
    try {
      await navigator.clipboard.writeText(input.value);
      status.textContent = 'Copied. Paste into VS Code Quick Open and press Enter.';
    } catch {
      input.focus();
      input.select();
      status.textContent = 'Location selected. Copy it and paste into VS Code Quick Open.';
    }
  });
});

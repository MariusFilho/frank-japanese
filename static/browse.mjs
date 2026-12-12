const browse = document.querySelector('[data-browse-menu]');

if (browse) {
  const toggle = browse.querySelector('summary');
  const panel = browse.querySelector('.browse-panel');

  document.addEventListener('click', event => {
    if (browse.open && !browse.contains(event.target)) browse.open = false;
  });
  browse.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !browse.open) return;
    event.preventDefault();
    browse.open = false;
    toggle.focus();
  });
  panel.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.button !== 0 || event.shiftKey || event.metaKey || event.ctrlKey || event.altKey) return;
    if (link.hasAttribute('data-browse-jump')) {
      const heading = panel.querySelector(link.hash);
      if (!heading) return;
      event.preventDefault();
      panel.scrollTop += heading.getBoundingClientRect().top - panel.getBoundingClientRect().top - 12;
      heading.focus({ preventScroll: true });
      return;
    }
    browse.open = false;
  });
}

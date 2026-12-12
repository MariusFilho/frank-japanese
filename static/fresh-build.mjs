// GitHub Pages lets browsers reuse a page for up to 10 minutes, so right after a
// deploy a reader can get an old page. Each build stamps its id into the page and
// into version.txt; when the live id differs, reload once. A reload makes the
// browser revalidate the page, so it comes back as the current build.
const meta = document.querySelector('meta[name="frank-build"]');
const reloadedFor = 'frank-japanese.reloaded-for';

async function checkBuild() {
  if (!meta) return;
  try {
    const response = await fetch(meta.dataset.versionUrl, { cache: 'no-store' });
    if (!response.ok) return;
    const live = (await response.text()).trim();
    if (!live || live === meta.content) return;
    // Reload once per new build, even if the CDN is still catching up.
    if (sessionStorage.getItem(reloadedFor) === live) return;
    sessionStorage.setItem(reloadedFor, live);
    location.reload();
  } catch {
    // Offline or storage blocked: keep the page as it is.
  }
}

checkBuild();
window.addEventListener('pageshow', event => {
  if (event.persisted) checkBuild();
});

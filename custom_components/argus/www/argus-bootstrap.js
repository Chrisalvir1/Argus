import './argus-brand-patch.js';
const url = new URL('./react-dist/argus-frontend.js?v=3.10.1&render=widget-editor', import.meta.url);
const rev = new URL(import.meta.url).searchParams.get('rev');
if (rev) url.searchParams.set('rev', rev);
const { applyArgusFrontend } = await import(url.href);
applyArgusFrontend();

/* Bản web riêng: gọi Claude API bằng khóa của chính người dùng, lưu trong trình duyệt. */
(() => {
  const get = k => { try { return localStorage.getItem(k) || ''; } catch { return ''; } };
  const set = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch {} };
  const models = [['claude-sonnet-5-6', 'Claude Sonnet 5.6 (chấm kỹ hơn)'], ['claude-haiku-5-5', 'Claude Haiku 5.5 (nhanh, rẻ hơn)']];
  const site = window.NHAI_SITE = {
    models,
    hasKey: () => !!get('nhai-site-key'),
    model: () => { const m = get('nhai-site-model'); return models.some(x => x[0] === m) ? m : models[0][0]; },
    save(key, model) { if (key) set('nhai-site-key', key); set('nhai-site-model', model); },
    clear() { set('nhai-site-key', ''); }
  };
  const b64 = blob => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1]); r.onerror = no; r.readAsDataURL(blob); });

  async function ask(prompt, opts = {}) {
    const content = [];
    for (const img of opts.images || []) content.push({ type: 'image', source: { type: 'base64', media_type: img.type, data: await b64(img) } });
    content.push({ type: 'text', text: prompt });
    let res;
    try {
      res = await fetch('https://api.anthropic.com/v1/messages', {
        method: 'POST',
        headers: { 'content-type': 'application/json', 'x-api-key': get('nhai-site-key'), 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true' },
        body: JSON.stringify({ model: site.model(), max_tokens: 8000, messages: [{ role: 'user', content }] })
      });
    } catch { throw { code: 'offline' }; }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = data.error?.message || '';
      throw { code: res.status === 401 || res.status === 403 ? 'bad_key' : /credit|billing/i.test(msg) ? 'no_credit' : res.status === 429 || res.status === 529 ? 'rate_limited' : 'api_' + res.status, message: msg };
    }
    return (data.content || []).filter(x => x.type === 'text').map(x => x.text).join('');
  }

  const sample = (prompt, opts) => ask(prompt, opts).then(text => ({ text }));
  sample.limits = async () => ({ images: true });
  sample.json = async (prompt, opts) => {
    const text = await ask(prompt + '\nChỉ trả về JSON, không thêm chữ nào khác.', opts);
    const from = text.search(/[[{]/), to = Math.max(text.lastIndexOf(']'), text.lastIndexOf('}'));
    try { return JSON.parse(text.slice(from, to + 1)); } catch { throw { code: 'bad_json' }; }
  };
  window.claude = { use: async name => (name === 'sample' && site.hasKey() ? sample : null) };
})();

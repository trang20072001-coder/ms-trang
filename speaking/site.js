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
  /* Không có khóa: nhờ người dùng chép yêu cầu sang claude.ai rồi dán câu trả lời về. */
  const parse = text => {
    const from = text.search(/[[{]/), to = Math.max(text.lastIndexOf(']'), text.lastIndexOf('}'));
    if (from < 0 || to <= from) throw new Error('json');
    return JSON.parse(text.slice(from, to + 1));
  };
  function bridge(prompt) {
    return new Promise((ok, no) => {
      const d = document.createElement('dialog');
      d.className = 'bridge';
      d.innerHTML = `<style>.bridge{border:0;border-radius:24px;padding:26px;width:min(560px,calc(100vw - 32px));max-height:88vh;overflow:auto;background:var(--card);color:var(--ink)}.bridge::backdrop{background:#3f1c2e88}.bridge ol{padding-left:22px;margin:12px 0}.bridge li{margin:8px 0}.bridge a{color:var(--blue);font-weight:700}</style>
        <h2>Nhờ Claude viết giúp, không cần khóa</h2>
        <ol><li>Bấm <b>Chép yêu cầu</b>.</li><li><a href="https://claude.ai/new" target="_blank" rel="noopener">Mở Claude</a>, dán vào và gửi. Việc này dùng hạn mức gói Claude của bạn.</li><li>Chép trọn câu trả lời, quay lại đây và dán vào ô dưới.</li></ol>
        <div class="row"><button class="go" id="br-copy" type="button">Chép yêu cầu</button><button id="br-x" type="button">Đóng</button></div>
        <label for="br-in" style="display:block;margin:16px 0 6px">Câu trả lời của Claude</label><textarea id="br-in" spellcheck="false" style="min-height:110px"></textarea>
        <p id="br-msg" class="sm" role="status" style="min-height:22px;margin-top:6px"></p><button class="go" id="br-ok" type="button">Dùng kết quả này</button>`;
      document.body.append(d);
      const q = s => d.querySelector(s), box = q('#br-in'), msg = t => { q('#br-msg').textContent = t; };
      const end = (fn, v) => { d.close(); d.remove(); fn(v); };
      const use = quiet => { let v; try { v = parse(box.value); } catch { if (!quiet) msg('Chưa đọc được. Hãy chép trọn câu trả lời của Claude rồi dán lại.'); return; } end(ok, v); };
      q('#br-copy').onclick = async () => { try { await navigator.clipboard.writeText(prompt); msg('Đã chép. Giờ mở Claude và dán vào.'); } catch { box.value = prompt; box.select(); msg('Bấm Ctrl+C để chép phần đang chọn, rồi xóa ô này.'); } };
      box.onpaste = () => setTimeout(() => use(true), 50);
      q('#br-ok').onclick = () => use(false);
      q('#br-x').onclick = () => end(no, { code: 'cancel' });
      d.oncancel = e => { e.preventDefault(); end(no, { code: 'cancel' }); };
      d.showModal();
    });
  }
  const manual = () => Promise.reject({ code: 'cancel' });
  manual.limits = async () => ({ images: false });
  manual.json = prompt => bridge(prompt + '\nChỉ trả về JSON, không thêm chữ nào khác.');
  window.claude = { use: async name => (name === 'sample' ? (site.hasKey() ? sample : manual) : null) };
})();

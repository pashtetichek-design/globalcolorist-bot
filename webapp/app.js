(() => {
'use strict';
const tg = window.Telegram && window.Telegram.WebApp;
const inTg = !!(tg && tg.initData);
const L = {
  ru: { home:'Главная', tickets:'Билеты', awards:'Конкурс', ask:'Спросить', pick:'Выбрать билет', wait:'Сообщить о старте продаж', waiting:'Сообщим о старте продаж', buy:'Купить билет', in:'Что входит', dress:'Что надеть', venue:'Где и когда', program:'Программа', speakers:'Спикеры', contact:'Написать организаторам', girls:'Девушкам', guys:'Парням', map:'Открыть карту', cal:'Добавить в календарь', date:'20 мая 2027, четверг', planned:'Площадка планируемая. Если она изменится, сообщим здесь.', awWait:'Сообщить, когда откроют приём', awWaiting:'Сообщим об открытии приёма', apply:'Подать работу', vote:'Проголосовать', rules:'Полные правила', how:'Как участвовать', under:'Стаж до 2 лет', over:'Стаж больше 2 лет', which:'Какой у вас стаж?', works:'Работы финалистов', askT:'Спросите что угодно', askP:'Отвечу про билеты, дресс-код, место и конкурс.', ph:'Ваш вопрос', send:'Отправить', think:'Печатаю…', msgT:'Написать организаторам', msgD:'Команда, партнёрство, участие или любой вопрос. Ответ придёт вам в Telegram.', msgPh:'Напишите сообщение', sent:'Отправлено организаторам', ok:'Готово, вы в списке', phone:'Оставить телефон', err:'Не получилось. Проверьте интернет и попробуйте ещё раз.', tgOnly:'Это работает внутри Telegram. Откройте бота.', load:'Не удалось загрузить. Попробуйте ещё раз.', retry:'Повторить', soon:'Продажи ещё не открыты. Нажмите на билет, и мы напишем вам в день старта.', open:'Продажи открыты. Выберите свой билет.', faq:'Частые вопросы', extra:'Кроме того, что в', chips:['Какой билет мне взять?','Как добраться до места?','Что надеть на форум?','Кто будет выступать?'] },
  uk: { home:'Головна', tickets:'Квитки', awards:'Конкурс', ask:'Запитати', pick:'Обрати квиток', wait:'Повідомити про старт продажів', waiting:'Повідомимо про старт продажів', buy:'Купити квиток', in:'Що входить', dress:'Що вдягти', venue:'Де й коли', program:'Програма', speakers:'Спікери', contact:'Написати організаторам', girls:'Дівчатам', guys:'Хлопцям', map:'Відкрити карту', cal:'Додати в календар', date:'20 травня 2027, четвер', planned:'Майданчик запланований. Якщо він зміниться, повідомимо тут.', awWait:'Повідомити, коли відкриють прийом', awWaiting:'Повідомимо про відкриття прийому', apply:'Подати роботу', vote:'Проголосувати', rules:'Повні правила', how:'Як взяти участь', under:'Стаж до 2 років', over:'Стаж понад 2 роки', which:'Який у вас стаж?', works:'Роботи фіналістів', askT:'Запитайте будь-що', askP:'Відповім про квитки, дрес-код, місце й конкурс.', ph:'Ваше запитання', send:'Надіслати', think:'Друкую…', msgT:'Написати організаторам', msgD:'Команда, партнерство, участь або будь-яке запитання. Відповідь прийде вам у Telegram.', msgPh:'Напишіть повідомлення', sent:'Надіслано організаторам', ok:'Готово, ви в списку', phone:'Залишити телефон', err:'Не вийшло. Перевірте інтернет і спробуйте ще раз.', tgOnly:'Це працює всередині Telegram. Відкрийте бота.', load:'Не вдалося завантажити. Спробуйте ще раз.', retry:'Повторити', soon:'Продажі ще не відкрито. Натисніть на квиток, і ми напишемо вам у день старту.', open:'Продажі відкрито. Оберіть свій квиток.', faq:'Часті запитання', extra:'Крім того, що в', chips:['Який квиток мені взяти?','Як дістатися до місця?','Що вдягти на форум?','Хто виступатиме?'] },
  en: { home:'Home', tickets:'Tickets', awards:'Contest', ask:'Ask', pick:'Choose a ticket', wait:'Tell me when sales open', waiting:'We’ll tell you when sales open', buy:'Buy ticket', in:'What’s included', dress:'What to wear', venue:'Where and when', program:'Program', speakers:'Speakers', contact:'Message the organizers', girls:'Women', guys:'Men', map:'Open the map', cal:'Add to calendar', date:'Thursday, 20 May 2027', planned:'This is the planned venue. If it changes, we’ll say so here.', awWait:'Tell me when entries open', awWaiting:'We’ll tell you when entries open', apply:'Submit your work', vote:'Vote', rules:'Full rules', how:'How to enter', under:'Up to 2 years', over:'More than 2 years', which:'How long have you worked?', works:'Finalists', askT:'Ask me anything', askP:'I can help with tickets, dress code, venue and the contest.', ph:'Your question', send:'Send', think:'Typing…', msgT:'Message the organizers', msgD:'Teams, partnership, taking part or any question. The reply will come to you in Telegram.', msgPh:'Write your message', sent:'Sent to the organizers', ok:'Done, you’re on the list', phone:'Leave a phone number', err:'That didn’t work. Check your connection and try again.', tgOnly:'This works inside Telegram. Please open the bot.', load:'Couldn’t load. Please try again.', retry:'Try again', soon:'Sales aren’t open yet. Tap a ticket and we’ll message you on the day they start.', open:'Sales are open. Choose your ticket.', faq:'Common questions', extra:'On top of', chips:['Which ticket should I get?','How do I get there?','What should I wear?','Who is speaking?'] },
  pl: { home:'Start', tickets:'Bilety', awards:'Konkurs', ask:'Zapytaj', pick:'Wybierz bilet', wait:'Powiadom o starcie sprzedaży', waiting:'Powiadomimy o starcie sprzedaży', buy:'Kup bilet', in:'Co zawiera', dress:'W co się ubrać', venue:'Gdzie i kiedy', program:'Program', speakers:'Prelegenci', contact:'Napisz do organizatorów', girls:'Kobiety', guys:'Mężczyźni', map:'Otwórz mapę', cal:'Dodaj do kalendarza', date:'czwartek, 20 maja 2027', planned:'To planowane miejsce. Jeśli się zmieni, damy znać tutaj.', awWait:'Powiadom o starcie zgłoszeń', awWaiting:'Powiadomimy o starcie zgłoszeń', apply:'Zgłoś pracę', vote:'Zagłosuj', rules:'Pełny regulamin', how:'Jak wziąć udział', under:'Staż do 2 lat', over:'Staż ponad 2 lata', which:'Jaki masz staż?', works:'Prace finalistów', askT:'Zapytaj o cokolwiek', askP:'Pomogę z biletami, dress code’em, miejscem i konkursem.', ph:'Twoje pytanie', send:'Wyślij', think:'Piszę…', msgT:'Napisz do organizatorów', msgD:'Zespół, partnerstwo, udział lub dowolne pytanie. Odpowiedź przyjdzie na Telegramie.', msgPh:'Napisz wiadomość', sent:'Wysłano do organizatorów', ok:'Gotowe, jesteś na liście', phone:'Zostaw numer telefonu', err:'Nie udało się. Sprawdź internet i spróbuj ponownie.', tgOnly:'To działa w Telegramie. Otwórz bota.', load:'Nie udało się wczytać. Spróbuj ponownie.', retry:'Spróbuj ponownie', soon:'Sprzedaż jeszcze nie ruszyła. Dotknij biletu, a napiszemy w dniu startu.', open:'Sprzedaż trwa. Wybierz swój bilet.', faq:'Częste pytania', extra:'Oprócz tego, co w', chips:['Który bilet wybrać?','Jak dojechać?','W co się ubrać?','Kto wystąpi?'] },
};
const COLORS = { fan:'#f2cf5b', business:'#b79cff', vip:'#f0f3f6', black:'#8f99a6' };
const ACCENT = { awards:'var(--cobalt)', dress:'var(--fuchsia)' };
const ICON = {
  home:'<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>', tickets:'<path d="M3 8a2 2 0 012-2h14a2 2 0 012 2v2a2 2 0 000 4v2a2 2 0 01-2 2H5a2 2 0 01-2-2v-2a2 2 0 000-4zM14 6v12"/>',
  awards:'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>', ask:'<path d="M4 5h16v11H10l-5 4v-4H4z"/>' };
let D, PLAN = '', lang = 'ru', leads = [], screen = 'home', who = 'w', level = 'novice', chat = [], busy = false;
const stack = [];
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));
const t = k => L[lang][k];
const s = k => { const v = (D.strings[k] || {}); return esc(v[lang] || v.ru || ''); };
const has = (kind, tier) => leads.includes(kind + (tier ? ':' + tier : ''));
const buzz = k => { try { tg.HapticFeedback.notificationOccurred(k); } catch (e) {} };

async function post(path, body) {
  const r = await fetch('/api/' + path, { method:'POST', headers:{ 'Content-Type':'application/json' }, body: JSON.stringify({ init: tg.initData, ...body }) });
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
let toastT;
function toast(m) { const e = $('#toast'); e.textContent = m; e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), 3200); }
function open(url) { inTg ? tg.openLink(url) : window.open(url, '_blank', 'noopener'); }

const tile = (go, img, label, cls = '', pos = '') => `<button class="tile ${cls}" data-go="${go}" style="background-image:url(/img/${img});${pos ? '--p:' + pos : ''}"><span>${esc(label)}</span></button>`;
// These three come with the 2027 price list; until the site has them, there is nothing to show.
const party = act => !(D.extras || []).length ? '' : `<h2>BEAUTY IN BLACK</h2><p class="mut sm">${s('x_dress')}</p><div class="stack" style="margin-top:12px">${D.extras.map(x => `<div class="card extra"><p>${s(x.key)}</p><b>${x.price} €</b>${act(x.id)}</div>`).join('')}</div><p class="sm" style="margin-top:12px">${s('x_incl')}</p><p class="mut sm">${s('x_alc')}</p>`;
const plan = () => !PLAN || !D.strings.pl_title ? '' : `<h2>${s('pl_title')}</h2><p class="mut sm">${s('pl_note')}</p><div class="planbox">${PLAN.replace(/(data-i18n="(\w+)">)[^<]*/g, (_, a, k) => a + s(k))}</div>`;
const offers = () => !D.strings.x_sp ? '' : `<div class="stack" style="margin-top:24px">${['x_sp','x_inst'].map(k => `<div class="card"><h3>${s(k)}</h3><p class="mut">${s(k + '_d')}</p></div>`).join('')}<button class="btn ghost" data-go="contact">${esc(t('contact'))}</button></div>`;
const V = {
  home() {
    const days = Math.max(0, Math.ceil((new Date(D.day + 'T00:00:00+02:00') - Date.now()) / 864e5));
    return `<div class="langs">${Object.keys(L).map(l => `<button data-lang="${l}" aria-pressed="${l === lang}">${l === 'uk' ? 'UA' : l.toUpperCase()}</button>`).join('')}</div>
    <header class="hero"><div><h1>GLOBAL COLORIST <i>2027</i></h1><p>${s('h_lead')}</p></div></header>
    <p class="count"><b>${days}</b> ${s('h_s3')}</p>
    <button class="btn" data-go="tickets">${esc(t('pick'))}</button>
    <div class="tiles">${tile('dress','dress-4.webp',t('dress'),'','50% 12%')}${tile('venue','kaif-interior.webp',t('venue'))}${tile('awards','awards.webp',s('nav_awards'),'wide','70% 30%')}${tile('program','party-4300.webp',t('program'),'','50% 45%')}${tile('contact','organizer.webp',t('contact'))}</div>
    <h2>${esc(t('faq'))}</h2>${[1,2,3].map(i => `<details class="q"><summary>${s('q'+i)}</summary><p>${s('q'+i+'a')}</p></details>`).join('')}`;
  },
  tickets() {
    // the button under a tier or a party entry: buy when sales are open, otherwise ask to be told
    const act = id => D.tickets_open ? `<button class="btn" data-url="checkout.html?tier=${id}">${esc(t('buy'))}</button>` : `<button class="btn ${has('ticket', id) ? 'done' : ''}" data-lead="ticket" data-tier="${id}" ${has('ticket', id) ? 'disabled' : ''}>${esc(has('ticket', id) ? t('waiting') : t('wait'))}</button>`;
    const col = (i, prev) => { // show only what a tier adds to the one before it
      let g = '', out = '';
      for (const f of D.features) {
        if (f.group) { g = f.key; continue; }
        const v = f.vals && f.vals[i];
        if (!f.cols[i] || (prev >= 0 && f.cols[prev] && !(v && v !== f.vals[prev]))) continue;
        out += `<li>${s(f.key)}${v ? ': ' + s(v) : ''}</li>`;
      }
      return out;
    };
    return `<h1>${s('t_title')}</h1><p class="mut">${esc(D.tickets_open ? t('open') : t('soon'))}</p><div class="stack" style="margin-top:20px">${D.tiers.map((x, i) => {
      const prev = D.tiers[i - 1];
      return `<details class="tier" name="tier" style="--c:${COLORS[x.id]}"><summary><span class="sw"></span><span class="tx"><h3>${esc(x.name)}</h3><p class="mut sm">${s(x.desc)}</p><p class="more">${esc(t('in'))}</p></span><span class="pr">${x.price} €</span></summary>
      <ul>${prev ? `<li class="g">${esc(t('extra'))} ${esc(prev.name)}:</li>` : ''}${col(i, i - 1)}</ul>
      ${act(x.id)}</details>`; }).join('')}</div>${party(act)}${plan()}${offers()}`;
  },
  dress() {
    const p = who === 'w' ? 'dw' : 'dm', off = who === 'w' ? 4 : 1;
    return `<h1>${esc(t('dress'))}</h1><p class="mut">${s('d_title')}</p>
    <div class="bar" aria-hidden="true"><i></i><i style="background:#0fc6c9"></i><i style="background:#ff1f96"></i><i style="background:#2a45ff"></i><i style="background:#e8202a"></i></div><p>${s('d_r1')}. ${s('d_r2')}</p>
    <div class="seg"><button data-who="w" aria-pressed="${who==='w'}">${esc(t('girls'))}</button><button data-who="m" aria-pressed="${who==='m'}">${esc(t('guys'))}</button></div>
    <div class="looks" tabindex="0">${[1,2,3].map(i => `<article class="look"><img src="/img/dress-${off+i-1}.webp" alt="" width="512" height="512"><div><h3>${s(p+i+'_t')}</h3><p class="mut">${s(p+i+'_d')}</p></div></article>`).join('')}</div>
    <p style="margin-top:20px">${s('d_note')}</p>`;
  },
  venue() {
    return `<h1>KAIF Events</h1><p>${esc(t('date'))}</p><p class="mut">Kolejowa 39, 01-210 Warszawa</p><img class="photo" src="/img/kaif-interior.webp" alt="" width="900" height="675">
    <div class="stack"><button class="btn" data-url="https://www.google.com/maps/search/?api=1&query=KAIF%20Events%2C%20Kolejowa%2039%2C%20Warszawa">${esc(t('map'))}</button>
    <button class="btn ghost" data-url="https://calendar.google.com/calendar/render?action=TEMPLATE&text=GLOBAL%20COLORIST%202027&dates=20270520/20270521&location=KAIF%20Events%2C%20Kolejowa%2039%2C%20Warszawa">${esc(t('cal'))}</button></div>
    <p class="mut sm" style="margin-top:16px">${esc(t('planned'))}</p>
    <img class="photo" src="/img/kaif-dance-floor.webp" alt="" loading="lazy">${plan()}`;
  },
  program() {
    return `<h1>${s('p_title')}</h1><p class="mut">${esc(t('date'))}</p><div class="rows">${[1,2,3,4,5].map(i => `<div><h3>${s(`p${i}_t`) || ['','','','','Fashion Party','Networking'][i]}</h3><p>${s(`p${i}_d`)}</p></div>`).join('')}</div>
    <h2>${esc(t('speakers'))}</h2><p>${s('s_note')}</p>
    <h2>Fashion Party</h2><div class="looks" tabindex="0">${['4502','4314','4842','4175','2311'].map(n => `<div class="look" style="flex-basis:62%"><img style="aspect-ratio:3/4" src="/img/party-${n}.webp" alt="" loading="lazy"></div>`).join('')}</div>`;
  },
  awards() {
    const n = level === 'novice', on = has('awards');
    const main = D.entries_open ? `<button class="btn" data-url="awards-entry.html">${esc(t('apply'))}</button>` : `<button class="btn ${on ? 'done' : ''}" data-lead="awards" ${on ? 'disabled' : ''}>${esc(on ? t('awWaiting') : t('awWait'))}</button>`;
    const works = D.voting_open ? `<h2>${esc(t('works'))}</h2><div class="works">${D.finalists.map(f => `<figure><img loading="lazy" src="/api/photo/${esc(f.id)}" alt=""><figcaption>${esc(f.cat)} №${f.num}${f.name ? ' · ' + esc(f.name) : ''}</figcaption></figure>`).join('')}</div><button class="btn" style="margin-top:12px" data-url="vote.html">${esc(t('vote'))}</button>` : '';
    return `<h1>${s('nav_awards')}</h1><p class="mut">Global Colorist Awards 2027</p><img class="photo" style="aspect-ratio:16/10" src="/img/awards.webp" alt="" width="1100" height="688">${works}
    <h2>${esc(t('which'))}</h2><div class="seg"><button data-level="novice" aria-pressed="${n}">${esc(t('under'))}</button><button data-level="pro" aria-pressed="${!n}">${esc(t('over'))}</button></div>
    <div class="card"><h3>${n ? 'NOVICE' : 'PRO'}</h3><p>${s(n ? 'a_free' : 'a_paid')}</p></div>
    <h2>${esc(t('how'))}</h2><div class="rows"><div>${s('ru_s1a')} #GlobalColoristAwards2027</div><div>${s('ru_s2')}</div><div>${s('ru_s3')}</div></div><p class="mut sm" style="margin:4px 0 20px">${s('ru_p3')}</p>
    <div class="stack">${main}<button class="btn ghost" data-url="awards-rules.html">${esc(t('rules'))}</button></div>`;
  },
  contact() {
    return `<h1>${esc(t('msgT'))}</h1><p class="mut">${esc(t('msgD'))}</p><form data-form="msg"><textarea name="text" maxlength="1500" required placeholder="${esc(t('msgPh'))}" aria-label="${esc(t('msgPh'))}"></textarea>
    <div class="stack"><button class="btn">${esc(t('send'))}</button><button type="button" class="btn ghost" data-phone>${esc(t('phone'))}</button></div></form>`;
  },
  ask() {
    return `<h1>${esc(t('askT'))}</h1><p class="mut" style="margin-bottom:18px">${esc(t('askP'))}</p><div class="chat" aria-live="polite">${chat.length ? chat.map(m => `<div class="msg ${m.me ? 'me' : ''}">${esc(m.x)}</div>`).join('') : `<div class="chips">${t('chips').map(c => `<button data-chip>${esc(c)}</button>`).join('')}</div>`}${busy ? `<div class="msg wait">${esc(t('think'))}</div>` : ''}</div>
    <div class="ask"><form data-form="ask"><input name="q" maxlength="1000" autocomplete="off" enterkeyhint="send" placeholder="${esc(t('ph'))}" aria-label="${esc(t('ph'))}"><button class="btn" aria-label="${esc(t('send'))}">↑</button></form></div>`;
  },
};

function draw(top) {
  document.documentElement.lang = lang;
  document.body.style.setProperty('--accent', ACCENT[screen] || 'var(--tiffany)');
  document.body.classList.remove('kb');
  $('#view').innerHTML = V[screen]();
  $('#nav').innerHTML = ['home','tickets','awards','ask'].map(k => `<button data-tab="${k}" ${screen === k ? 'aria-current="page"' : ''}><svg viewBox="0 0 24 24" aria-hidden="true">${ICON[k]}</svg>${esc(t(k))}</button>`).join('');
  if (top) scrollTo(0, 0);
  if (screen === 'ask' && chat.length) scrollTo(0, document.body.scrollHeight);
  if (inTg) stack.length ? tg.BackButton.show() : tg.BackButton.hide();
}
function go(k, tab) {
  if (!V[k] || k === screen) return scrollTo({ top: 0, behavior: 'smooth' });
  if (tab) stack.length = 0; else stack.push(screen);
  screen = k; draw(true);
}
function back() { screen = stack.pop() || 'home'; draw(true); }

async function lead(body, btn) {
  if (!inTg) return toast(t('tgOnly'));
  btn.disabled = true;
  try {
    leads = (await post('lead', body)).leads;
    buzz('success');
    return true;
  } catch (e) { btn.disabled = false; buzz('error'); toast(t('err')); }
}
async function ask(q) {
  q = q.trim(); if (!q || busy) return;
  if (!inTg) return toast(t('tgOnly'));
  chat.push({ me: 1, x: q }); busy = true; draw();
  try { chat.push({ x: (await post('ask', { q })).a }); } catch (e) { chat.push({ x: t('err') }); }
  busy = false; if (screen === 'ask') draw();
}

document.addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset;
  if (d.go) go(d.go);
  else if (d.tab) go(d.tab, true);
  else if (d.lang) { lang = d.lang; draw(); if (inTg) post('me', { lang }).catch(() => {}); }
  else if (d.who) { who = d.who; draw(); }
  else if (d.level) { level = d.level; draw(); }
  else if (d.url) open(/^https:/.test(d.url) ? d.url : D.site + '/' + d.url);
  else if (d.lead) { if (await lead({ kind: d.lead, tier: d.tier }, b)) { b.classList.add('done'); b.textContent = t(d.lead === 'ticket' ? 'waiting' : 'awWaiting'); toast(t('ok')); } }
  else if ('chip' in d) ask(b.textContent);
  else if ('phone' in d) { if (!inTg) toast(t('tgOnly')); else tg.requestContact(ok => { if (ok) { buzz('success'); toast(t('sent')); } }); }
  else if ('retry' in d) boot();
});
document.addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.target;
  if (f.dataset.form === 'ask') return ask(f.q.value);
  const text = f.text.value.trim(), btn = f.querySelector('.btn');
  if (text && await lead({ kind: 'message', text }, btn)) { f.reset(); btn.disabled = false; toast(t('sent')); }
});
// The phone keyboard covers the tab bar, so the bar steps aside while typing a question.
document.addEventListener('focusin', e => { if (e.target.matches('.ask input')) document.body.classList.add('kb'); });
document.addEventListener('focusout', () => setTimeout(() => document.body.classList.remove('kb'), 120));

async function boot() {
  const p = new URLSearchParams(location.search);
  const code = ((tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.language_code) || navigator.language || 'ru').slice(0, 2);
  lang = L[p.get('lang')] ? p.get('lang') : L[code] ? code : 'ru';
  if (V[p.get('s')]) screen = p.get('s');
  try {
    const me = inTg ? post('me', {}).catch(() => null) : null;
    [D, PLAN] = await Promise.all([fetch('/api/content').then(r => r.json()), fetch('/plan.svg').then(r => r.ok ? r.text() : '').catch(() => '')]);
    const m = await me;
    if (m) { leads = m.leads; if (L[m.lang]) lang = m.lang; }
    if (screen !== 'home' && !['tickets','awards','ask'].includes(screen)) stack.push('home');
    draw(true);
  } catch (e) { $('#view').innerHTML = `<p style="margin:30vh 0 16px">${esc(t('load'))}</p><button class="btn" data-retry>${esc(t('retry'))}</button>`; }
}
if (tg) {
  tg.ready(); tg.expand();
  try { tg.setHeaderColor('#0b0d10'); tg.setBackgroundColor('#0b0d10'); tg.setBottomBarColor('#101419'); } catch (e) {}
  tg.BackButton.onClick(back);
}
boot();
})();

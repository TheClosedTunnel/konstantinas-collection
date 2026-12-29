/**
 * KonstantinAS Collection — "Register interest" backend.
 *
 * Paste this whole file into a Google Sheet: Extensions → Apps Script.
 * Deploy → New deployment → Web app, Execute as: Me, Who has access: Anyone.
 * Put the web app URL into content/config.json → "interest_endpoint" and rebuild the site.
 *
 * The buyers' names and emails live only in this private Google Sheet,
 * never in the public website repository.
 *
 * Sheets (created automatically on the first request, or via the menu):
 *   Requests – one row per request: date, item, price at the time, offer, name, email, comment …
 *   Summary  – per item: listed price, unique requests (by email), all requests, last request.
 * Menu "Collection" (in the Sheet):
 *   Notify registrants about an item… – when an item comes off hold, emails everyone who
 *     registered interest in it, once, with the link to its page (in their language).
 *   Refresh summary.
 */

// ---------- settings ----------
var SITE_URL = 'https://theclosedtunnel.github.io/konstantinas-collection'; // no trailing slash
var SENDER_NAME = 'KonstantinAS Collection';
var SEND_CONFIRMATION = true;   // thank-you email to the buyer (once per email and item)
var NOTIFY_ME = true;           // short email to you about each new request
var WHATSAPP = '+357 99201228';

// Items that can be on hold. Slug → name used in emails.
var ITEMS = {
  'triamp': 'Hughes & Kettner TriAmp MK II',
  'les-paul-custom': 'Gibson Les Paul Custom',
  'rickenbacker': 'Rickenbacker 360/12',
  'hd6x': 'Gibson Les Paul HD.6X-PRO Digital',
  'hofner': 'Höfner 500/2 Club Bass',
  'stratocaster': 'Fender Stratocaster'
};
var LANGS = ['en', 'el', 'ru', 'es'];

var MAIL = {
  en: {
    confirmSubject: 'Thank you for your interest: {item}',
    confirmBody: 'Hello {name},\n\nThank you for your interest in the {item}. You’ll be among the first to know when this instrument becomes available.\n\n{url}\n\nKonstantinAS Collection · Limassol, Cyprus\nWhatsApp ' + WHATSAPP,
    saleSubject: 'Now on sale: {item}',
    saleBody: 'Hello {name},\n\nYou registered interest in the {item}. It is now on sale, and you are among the first to hear about it:\n\n{url}\n\nTo arrange a viewing in Limassol, reply to this email or write on WhatsApp ' + WHATSAPP + '.\n\nKonstantinAS Collection'
  },
  ru: {
    confirmSubject: 'Спасибо за ваш интерес: {item}',
    confirmBody: 'Здравствуйте, {name}!\n\nСпасибо за интерес к {item}. Вы одним из первых узнаете, когда этот инструмент поступит в продажу.\n\n{url}\n\nKonstantinAS Collection · Лимасол, Кипр\nWhatsApp ' + WHATSAPP,
    saleSubject: 'Теперь в продаже: {item}',
    saleBody: 'Здравствуйте, {name}!\n\nВы оставляли заявку на {item}. Теперь инструмент в продаже, и вы узнаёте об этом одним из первых:\n\n{url}\n\nЧтобы договориться о просмотре в Лимасоле, ответьте на это письмо или напишите в WhatsApp ' + WHATSAPP + '.\n\nKonstantinAS Collection'
  },
  el: {
    confirmSubject: 'Σας ευχαριστούμε για το ενδιαφέρον σας: {item}',
    confirmBody: 'Γεια σας {name},\n\nΣας ευχαριστούμε για το ενδιαφέρον σας για το {item}. Θα είστε από τους πρώτους που θα μάθουν όταν αυτό το όργανο διατεθεί προς πώληση.\n\n{url}\n\nKonstantinAS Collection · Λεμεσός, Κύπρος\nWhatsApp ' + WHATSAPP,
    saleSubject: 'Τώρα προς πώληση: {item}',
    saleBody: 'Γεια σας {name},\n\nΔηλώσατε ενδιαφέρον για το {item}. Διατίθεται πλέον προς πώληση και είστε από τους πρώτους που το μαθαίνουν:\n\n{url}\n\nΓια να κανονίσετε μια επίσκεψη στη Λεμεσό, απαντήστε σε αυτό το email ή γράψτε στο WhatsApp ' + WHATSAPP + '.\n\nKonstantinAS Collection'
  },
  es: {
    confirmSubject: 'Gracias por su interés: {item}',
    confirmBody: 'Hola, {name}:\n\nGracias por su interés en {item}. Será de los primeros en saber cuándo este instrumento esté a la venta.\n\n{url}\n\nKonstantinAS Collection · Limasol, Chipre\nWhatsApp ' + WHATSAPP,
    saleSubject: 'Ya a la venta: {item}',
    saleBody: 'Hola, {name}:\n\nUsted registró su interés en {item}. Ya está a la venta y es de los primeros en saberlo:\n\n{url}\n\nPara concertar una visita en Limasol, responda a este correo o escríbanos por WhatsApp ' + WHATSAPP + '.\n\nKonstantinAS Collection'
  }
};

var HEAD = ['Date', 'Item', 'Slug', 'Listed price €', 'Offered price €', 'Name', 'Email',
            'Message', 'Comment', 'Language', 'Page', 'Notified on sale'];
var C = {}; HEAD.forEach(function (h, i) { C[h] = i; });

// ---------- web app ----------
function doGet() {
  return ContentService.createTextOutput('KonstantinAS Collection interest form: OK');
}

function doPost(e) {
  try {
    return json_(record_((e && e.parameter) || {}));
  } catch (err) {
    console.error(err);
    return json_({ ok: false, error: String(err && err.message || err) });
  }
}

function record_(p) {
  var slug = String(p.slug || '');
  if (!ITEMS.hasOwnProperty(slug)) return { ok: false, error: 'unknown item' };
  var email = clean_(p.email, 150).toLowerCase();
  var name = clean_(p.name, 100);
  if (!name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, error: 'name or email' };
  var lang = LANGS.indexOf(p.lang) >= 0 ? p.lang : 'en';
  var url = pageUrl_(lang, slug);
  var price = toInt_(p.price), offer = toInt_(p.offer);
  var spam = !!clean_(p.hp_check, 200);                 // hidden field: bots fill it; kept, but flagged and no emails
  var comment = clean_(p.comment, 1000);

  var lock = LockService.getScriptLock(); lock.waitLock(20000);
  var repeat;
  try {
    var sh = requests_();
    repeat = sh.getDataRange().getValues().slice(1).some(function (r) {
      return r[C['Slug']] === slug && String(r[C['Email']]).toLowerCase() === email;
    });
    sh.appendRow([new Date(), ITEMS[slug], slug, price, offer, safe_(name), safe_(email),
                  safe_(clean_(p.message, 300)), safe_((spam ? '[possible spam] ' : '') + comment), lang, url, '']);
    refreshSummary();
  } finally { lock.releaseLock(); }

  var mailed = true;
  if (!spam) {
    try {
      if (SEND_CONFIRMATION && !repeat) send_(email, name, lang, slug, url, 'confirm');
      if (NOTIFY_ME) {
        MailApp.sendEmail(Session.getEffectiveUser().getEmail(),
          'New interest: ' + ITEMS[slug] + (repeat ? ' (repeat)' : ''),
          [ITEMS[slug] + ' · €' + price, 'Offer: ' + (offer ? '€' + offer : '—'), name + ' <' + email + '>',
           'Comment: ' + (comment || '—'), url].join('\n'),
          { name: SENDER_NAME });
      }
    } catch (err) { console.error(err); mailed = false; }  // the request is saved even if email fails
  }
  return { ok: true, mailed: mailed };
}

/** Run this once from the editor (select testSetup → Run): it asks for all permissions and sends you a test email. */
function testSetup() {
  requests_(); refreshSummary();
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), 'KonstantinAS Collection: test', 'Sheet and email work. Emails left today: ' + MailApp.getRemainingDailyQuota());
}

// ---------- menu ----------
function onOpen() {
  SpreadsheetApp.getUi().createMenu('Collection')
    .addItem('Notify registrants about an item…', 'notifyItemPrompt')
    .addItem('Refresh summary', 'refreshSummary')
    .addToUi();
}

function notifyItemPrompt() {
  var ui = SpreadsheetApp.getUi();
  var res = ui.prompt('Item is now on sale',
    'Type the item code: ' + Object.keys(ITEMS).join(', '), ui.ButtonSet.OK_CANCEL);
  if (res.getSelectedButton() !== ui.Button.OK) return;
  var slug = res.getResponseText().trim().toLowerCase();
  if (!ITEMS.hasOwnProperty(slug)) { ui.alert('Unknown item code: ' + slug); return; }
  var todo = pending_(slug);
  if (!todo.length) { ui.alert('Nobody is waiting for ' + ITEMS[slug] + '.'); return; }
  var go = ui.alert('Send "now on sale" email about ' + ITEMS[slug] + ' to ' + todo.length +
    ' people? Make sure the item is already on sale on the website.', ui.ButtonSet.YES_NO);
  if (go !== ui.Button.YES) return;
  ui.alert('Sent: ' + notifyItem(slug) + '.');
}

/** Emails every unique registrant of the item once, marks their rows. Returns how many were sent. */
function notifyItem(slug) {
  var sh = requests_(), now = new Date(), sent = 0;
  pending_(slug).forEach(function (g) {
    send_(g.email, g.name, g.lang, slug, pageUrl_(g.lang, slug), 'sale');
    g.rows.forEach(function (i) { sh.getRange(i + 1, C['Notified on sale'] + 1).setValue(now); });
    sent++;
  });
  return sent;
}

// Unique (by email) registrants of an item who have not been notified yet.
function pending_(slug) {
  var rows = requests_().getDataRange().getValues(), by = {}, list = [];
  for (var i = 1; i < rows.length; i++) {
    var r = rows[i];
    if (r[C['Slug']] !== slug || spam_(r)) continue;
    var em = String(r[C['Email']]).replace(/^'/, '').toLowerCase();
    var g = by[em];
    if (!g) { g = by[em] = { email: em, name: String(r[C['Name']]).replace(/^'/, ''), lang: r[C['Language']] || 'en', rows: [], done: false }; list.push(g); }
    g.rows.push(i);
    if (r[C['Notified on sale']]) g.done = true;
  }
  return list.filter(function (g) { return !g.done; });
}

function refreshSummary() {
  var ss = SpreadsheetApp.getActive();
  var rows = requests_().getDataRange().getValues().slice(1);
  var sum = ss.getSheetByName('Summary') || ss.insertSheet('Summary');
  var out = [['Item', 'Code', 'Listed price € (latest)', 'Unique requests', 'All requests', 'With own price', 'Last request']];
  Object.keys(ITEMS).forEach(function (slug) {
    var mine = rows.filter(function (r) { return r[C['Slug']] === slug && !spam_(r); });
    var uniq = {}, offers = 0, last = '', price = '';
    mine.forEach(function (r) {
      uniq[String(r[C['Email']]).toLowerCase()] = 1;
      if (r[C['Offered price €']]) offers++;
      last = r[C['Date']]; price = r[C['Listed price €']];
    });
    out.push([ITEMS[slug], slug, price, Object.keys(uniq).length, mine.length, offers, last]);
  });
  sum.clearContents();
  sum.getRange(1, 1, out.length, out[0].length).setValues(out);
  sum.getRange(1, 1, 1, out[0].length).setFontWeight('bold');
  sum.getRange(2, 7, out.length - 1, 1).setNumberFormat('dd.mm.yyyy hh:mm');
  sum.autoResizeColumns(1, out[0].length);
}

// ---------- helpers ----------
function requests_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName('Requests');
  if (!sh) {
    sh = ss.insertSheet('Requests', 0);
    sh.appendRow(HEAD);
    sh.getRange(1, 1, 1, HEAD.length).setFontWeight('bold');
    sh.setFrozenRows(1);
    sh.getRange('A:A').setNumberFormat('dd.mm.yyyy hh:mm');
  }
  return sh;
}

function send_(email, name, lang, slug, url, kind) {
  var m = MAIL[lang] || MAIL.en;
  function f(s) { return s.replace(/\{item\}/g, ITEMS[slug]).replace(/\{name\}/g, name).replace(/\{url\}/g, url); }
  MailApp.sendEmail(email, f(m[kind + 'Subject']), f(m[kind + 'Body']), { name: SENDER_NAME });
}

function pageUrl_(lang, slug) { return SITE_URL + '/' + (lang === 'en' ? '' : lang + '/') + slug + '/'; }
function clean_(v, max) { return String(v || '').replace(/[\u0000-\u001f]+/g, ' ').trim().slice(0, max); }
function safe_(v) { return /^[=+\-@]/.test(v) ? "'" + v : v; }   // no formulas from the web
function toInt_(v) { var n = parseInt(String(v || '').replace(/[^\d]/g, ''), 10); return n > 0 && n < 1e7 ? n : ''; }
function spam_(r) { return /^'?\[possible spam\]/.test(String(r[C['Comment']])); }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

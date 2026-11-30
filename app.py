import os, json, random, re, secrets, threading, time, unicodedata
from words1000 import WORDS_1000
from extra_bank import WORDS as EXTRA_WORDS, PROVERBS as EXTRA_PROVERBS
from flask import Flask, jsonify, redirect, render_template_string, request, send_from_directory
from storage import Store

app = Flask(__name__)
ROOT = os.path.dirname(os.path.abspath(__file__))
PASSWORD = os.environ.get('GAME_ADMIN_KEY', '')
ADMIN_USER = os.environ.get('GAME_ADMIN_USER', 'admin').strip() or 'admin'
PUBLIC = os.environ.get('GAME_PUBLIC_URL', '').strip().rstrip('/')
COOKIE = 'harf_session'
SESSION = secrets.token_urlsafe(32)
LOCK = threading.Lock()
STORE = Store()

DEFAULT_WORDS = ['مدرسة|مكان التعلم', 'مكتبة|مكان الكتب', 'مستشفى|مكان العلاج', 'مطار|السفر بالطيارة', 'سوق|مكان البيع والشراء', 'ملعب|مكان كرة القدم', 'حديقة|أشجار وورود', 'شباك|نافذة البيت', 'مفتاح|يفتح الباب', 'نافذة|زجاج ويدخل منها الضوء', 'خزانة|مكان الحفظ في البيت', 'مصباح|يضيء الغرفة', 'شمعة|نار صغيرة', 'سجادة|على أرض المجلس', 'وسادة|تحت الراس', 'مروحة|تبريد الصيف', 'ثلاجة|تحفظ الأكل بارد', 'غسالة|تغسل الملابس', 'ساعة|تقات الوقت', 'حقيبة|تشيل الدفاتر', 'محفظة|فيها الفلوس', 'نظارة|تنظر بيها واضح', 'مظلة|تستخدمها وقت المطير', 'صحن|فيه الأكل', 'كوب|تشرب فيه', 'ملعقة|تاكل فيها الشوربة', 'شوكة|أداة أكل', 'مقص|يقطع الورق', 'مسطرة|ترسم بيها خط مستقيم', 'دفتر|تكتب فيه', 'قلم|أداة الكتابة', 'ممحاة|تمسح الخطأ', 'مسمار|يشتغل معه بالمطرقة', 'مطرقة|تطرق المسامير', 'منشار|يقطع الخشب', 'سلم|تطلع فيه لفوق', 'حبل|شد وجر', 'سلسلة|حلقات مترابطة', 'قفل|يقفل الباب', 'جسر|يعبر فوقه النهر', 'نهر|ماء جاري', 'بحر|ماء وسمك ومراكب', 'صحراء|رمل وجمال', 'جبل|مرتفع وعالي', 'غابة|أشجار كثيفة', 'زهرة|ريحتها حلوة', 'شجرة|لها جذع وأوراق', 'ثمرة|شيء تاكلنه من الشجر']
DEFAULT_PROVERBS = ['اللي فات مات|الماضي ما يرجع', 'الجار قبل الدار|اختر جارك قبل بيتك', 'الصبر مفتاح الفرج|الصبر يفتح اللي مقفول', 'العين ما تعلى على الحاجب|الأقرب أولى بحقك', 'الوقت من ذهب|لا تضيع دقائقك', 'اللي يبي العسل يصبر على قرص النحل|كل نعمة لها عناء', 'اللي ما يعرف الصقر يشويه|من لا يعرف قيمة الشيء يسيء له', 'الطول طول نخلة|وصف الطويل', 'يد وحدة ما تصفق|التعاون أساس النجاح', 'القناعة كنز|الرضا غناء حقيقي', 'الصحة تاج فوق الرؤوس|الصحة أهم من الفلوس', 'العلم نور|قيمة العلم', 'البسمة تفتح القلوب|الابتسامة تقرّب الناس', 'الصديق وقت الضيق|الصداقة تظهر وقت الشدة', 'الطيب ما يضيع|الإحسان يرجع لصاحبه', 'كل واحد يجيب رزقه|الرزق موصول لكل واحد', 'وجهك أبيض|تعبير عن الشكر والتقدير', 'دام عزك|دعاء بالدوام', 'ما قصرت|شكر على التعاون', 'تسلم إيدك|شكر على العمل', 'يا هلا وغلا|كلمة ترحيب', 'حياك الله|ترحيب بالضيف', 'عقبال مئة سنة|دعاء بعمر طويل', 'عساكم من عواده|دعاء يقال في العيد', 'ربي يوفقك|دعاء بالنجاح', 'الله يعينك|تعاطف مع متعب', 'الله يعطيك العافية|شكر وتمنية', 'شد حيلك|تحفيز على المواصلة', 'خلها على الله|التوكل على الله', 'كل شي وله سنع|لكل شيء قيمته', 'على راسي|تعبير عن الاستعداد للخدمة', 'يا وقت السلامة|الحنين للماضي', 'عز الله إنك كريم|مدح وكرم', 'الضيف عند الله|تكريم الضيوف', 'ما شاء الله تبارك الله|إعجاب وتعويذة']

DATA = dict(room=None, players={}, score={'a':0,'b':0},
            bank={'word':list(WORDS_1000),'proverb':list(DEFAULT_PROVERBS)},
            harf=None, history=[], round=0)

_saved = STORE.load()
if _saved.get('room'): DATA['room'] = _saved['room']
if _saved.get('players'): DATA['players'] = _saved['players']
if _saved.get('score'): DATA['score'] = _saved['score']
if _saved.get('bank'): DATA['bank'] = _saved['bank']
if _saved.get('harf'): DATA['harf'] = _saved['harf']
if _saved.get('history'): DATA['history'] = _saved['history']
if _saved.get('round'): DATA['round'] = _saved['round']
DATA['cardEvents'] = _saved.get('cardEvents', [])[-30:]

def bank_item(x):
    if isinstance(x, dict):
        return dict(t=str(x.get('t', x.get('full', ''))).strip(), h=str(x.get('h', '')).strip(), level=x.get('level', 'medium'))
    t, sep, h = str(x).partition('|')
    return dict(t=t.strip(), h=h.strip())

def persist():
    STORE.save(dict(room=DATA['room'], players=DATA['players'], score=DATA['score'],
                    bank=DATA['bank'], harf=DATA['harf'], history=DATA['history'][-60:], round=DATA['round'], cardEvents=DATA['cardEvents']))

def norm(s):
    return re.sub(r'[\u064b-\u065f\u0670\u0640\s]', '', unicodedata.normalize('NFKC', str(s))).translate(str.maketrans('أإآٱىة', 'اااايه'))

LEVELS = ('easy', 'medium', 'hard')

def bank_key(text):
    return ''.join(c for c in norm(text) if c.isalpha())

def expansion(kind, original):
    blocked = {bank_key(bank_item(x)['t']) for x in original}
    groups = EXTRA_WORDS if kind == 'word' else EXTRA_PROVERBS
    quotas = (145, 140, 125) if kind == 'word' else (30, 30, 30)
    out = []
    for level, quota in zip(LEVELS, quotas):
        values = groups[level].split() if kind == 'word' else groups[level].splitlines()
        count = 0
        for text in values:
            key = bank_key(text)
            if len(key) < 3 or key in blocked:
                continue
            blocked.add(key)
            out.append(dict(t=text.strip(), h='', level=level))
            count += 1
            if count == quota:
                break
        if count != quota:
            raise ValueError(f'Incomplete word bank: {kind} {level}: {count}/{quota}')
    return out

def merge_bank(kind, original, saved):
    rows = {}
    for raw in [*original, *saved]:
        item = bank_item(raw)
        key = bank_key(item['t'])
        if key:
            rows[key] = item
    for item in expansion(kind, original):
        key = bank_key(item['t'])
        if key in rows:
            rows[key]['level'] = item['level']
        else:
            rows[key] = item
    return list(rows.values())

DATA['bank'] = {
    'word': merge_bank('word', WORDS_1000, DATA['bank'].get('word', [])),
    'proverb': merge_bank('proverb', DEFAULT_PROVERBS, DATA['bank'].get('proverb', [])),
}

def err(msg, status):
    return jsonify(error=msg), status

def admin():
    cookie = request.cookies.get(COOKIE, '')
    return bool(PASSWORD and cookie and secrets.compare_digest(cookie.encode(), SESSION.encode()))

def token():
    bearer = request.headers.get('Authorization', '')
    return bearer[7:] if bearer.startswith('Bearer ') else ''

def log(text):
    DATA['history'].append(dict(ts=round(time.time()), text=text))
    DATA['history'] = DATA['history'][-60:]

def harf_tick():
    h = DATA['harf']
    if not h: return
    now = time.time()
    if h['phase'] == 'count' and now >= h['countEnds']:
        h['phase'] = 'question'; h['endsAt'] = now + h['seconds']; persist()
    elif h['phase'] == 'question' and now >= h['endsAt']:
        h['phase'] = 'revealed'
        log('انتهى الوقت بلا إجابة — الحل: ' + h['full'])
        persist()

def harf_view(include_answer=False):
    h = DATA['harf']
    if not h: return None
    now = time.time()
    v = dict(phase=h['phase'], round=h['round'], soundId=h.get('soundId') or str(h['round']), masked=h['masked'], winner=h.get('winner'),
             kind=h.get('kind', 'word'), level=h.get('level', 'medium'), hint=h.get('hint', ''), attempts=h.get('attempts', {'a':5,'b':5}),
             full=h['full'] if (h['phase'] == 'revealed' or include_answer) else '')
    if h['phase'] == 'count':
        v['countLeft'] = max(0, round((h['countEnds'] - now) * 1000))
    elif h['phase'] == 'question':
        v['msLeft'] = max(0, round((h['endsAt'] - now) * 1000))
    return v

def harf_new(seconds):
    prev_kind = (DATA['harf'] or {}).get('kind')
    kind = 'proverb' if prev_kind == 'word' else 'word' if prev_kind == 'proverb' else random.choice(('word','proverb'))
    level = LEVELS[(DATA['round'] // 2) % len(LEVELS)]
    bank = DATA['bank'][kind]
    pool = [x for x in bank if x.get('level', 'medium') == level]
    item = random.choice(pool or bank)
    full = item['t']
    hint = item['h'] or ('مثل شعبي متداول' if kind == 'proverb' else 'كلمة متداولة')
    chars = list(full)
    letters = [i for i,c in enumerate(chars) if re.fullmatch(r'[ء-غف-يٱ]', c)]
    if level == 'easy':
        positions = (letters[0], letters[-1])
    elif level == 'hard':
        positions = letters[1:-1] or letters
    else:
        positions = letters
    pos = random.choice(positions)
    chars[pos] = '\uFF3F'
    DATA['round'] += 1
    DATA['harf'] = dict(phase='count', round=DATA['round'], soundId=secrets.token_hex(8), seconds=seconds, kind=kind, level=level,
                        masked=''.join(chars), full=full, hint=hint, char=chars_real(full, pos),
                        answer=norm(full[pos]).replace(' ',''), pos=pos,
                        attempts={'a':5,'b':5}, winner=None,
                        countEnds=time.time()+3, endsAt=0)
    log('جولة '+str(DATA['round'])+' — ' + ('مثل' if kind=='proverb' else 'كلمة') + ': ' + full)
    persist()

def chars_real(text, pos):
    return text[pos]

LOGIN = '''<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>لعبة الحرف الناقص — دخول الإدارة</title><style>*{box-sizing:border-box}body{background:#081b42;color:#f2f7ff;font:18px system-ui;margin:0;padding:1rem}main{max-width:28rem;margin:10vh auto;background:#12294f;padding:1.5rem;border:1px solid #3977ab;border-radius:16px}input,button{box-sizing:border-box;width:100%;padding:.7rem;margin:.4rem 0;font:inherit;border-radius:9px;border:1px solid #8292bd;background:#0a1e3f;color:#fff}button{background:#e6fa88;color:#11182e;border:0;font-weight:bold}a{color:#9fd0ff}</style><main><h1>لعبة الحرف الناقص</h1><p>دخول الإدارة</p>{% if note %}<p role="alert" style="color:#ffb3ab">{{ note }}</p>{% endif %}<form method="post" action="/admin"><label>اسم المستخدم<input name="username" required autocomplete="username" maxlength="100"></label><label>كلمة المرور<input type="password" name="key" required autocomplete="current-password" maxlength="256"></label><button>دخول الإدارة</button></form><p><a href="/">الرجوع إلى تسجيل اللاعبين</a></p></main></html>'''

SETUP = '''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>إنشاء الغرفة — لعبة الحرف الناقص</title><style>*{box-sizing:border-box}body{background:#081b42;color:#f2f7ff;font:18px system-ui;margin:0;padding:1rem}main{max-width:29rem;margin:7vh auto;background:#12294f;padding:1.5rem;border:1px solid #3977ab;border-radius:16px}input,button{display:block;width:100%;padding:.7rem;margin:.4rem 0 1rem;font:inherit;border-radius:9px;border:1px solid #8292bd;background:#0a1e3f;color:#fff}button{background:#e6fa88;color:#11182e;border:0;font-weight:bold;cursor:pointer}{% if note %}<p role="alert" style="color:#ffb3ab">{{ note }}</p>{% endif %}</style><main><h1>أنشئ غرفة اللعبة</h1><p>اكتب اسمك واسم الغرفة. بعدها يظهر باركود فريق أ وباركود فريق ب.</p><form method="post" action="/setup"><label>اسم القائد<input name="leader" maxlength="30" required value="{{ leader }}"></label><label>اسم الغرفة<input name="room" maxlength="40" required value="{{ room }}"></label><button>إنشاء الغرفة</button></form></main></html>'''

@app.get('/round-audio.js')
def round_audio():
    return send_from_directory(ROOT, 'round-audio.js', max_age=0)

@app.get('/health')
def health():
    return 'ok' if PASSWORD else ('missing GAME_ADMIN_KEY', 503)

@app.get('/')
def home():
    return send_from_directory(ROOT, 'player.html')

@app.route('/admin', methods=['GET','POST'])
def login():
    if admin():
        return redirect('/host', 303)
    if not PASSWORD:
        return render_template_string(LOGIN, note='اضبط مفتاح القائد في إعدادات الاستضافة أولًا.'), 503
    if request.method == 'POST':
        value = request.form.get('key', '')
        user = request.form.get('username', '').strip()
        if len(user) <= 100 and len(value) <= 256 and secrets.compare_digest(user.encode(), ADMIN_USER.encode()) and secrets.compare_digest(value.encode(), PASSWORD.encode()):
            r = redirect('/host', 303)
            r.set_cookie(COOKIE, SESSION, httponly=True, secure=request.is_secure or PUBLIC.startswith('https://'), samesite='Strict')
            return r
        return render_template_string(LOGIN, note='اسم المستخدم أو كلمة المرور غير صحيحة.'), 403
    return render_template_string(LOGIN, note='')

@app.route('/setup', methods=['GET','POST'])
def setup():
    if not admin():
        return redirect('/admin', 303)
    with LOCK:
        if DATA['room']:
            return redirect('/host', 303)
        if request.method == 'POST':
            leader, room = request.form.get('leader','').strip(), request.form.get('room','').strip()
            if not (1 <= len(leader) <= 30 and 1 <= len(room) <= 40):
                return render_template_string(SETUP, note='اكتب اسم القائد واسم الغرفة ضمن الحد المسموح.', leader=leader[:30], room=room[:40]), 400
            DATA['room'] = dict(leader=leader, name=room,
                                codes={t: secrets.token_urlsafe(14) for t in ('a','b')})
            persist()
    return redirect('/host', 303)

@app.get('/host')
def host():
    if not admin():
        return redirect('/admin', 303)
    if not DATA['room']:
        return render_template_string(SETUP, note='', leader='')
    return send_from_directory(ROOT, 'host.html')

@app.after_request
def no_cache_redirects(resp):
    if resp.status_code in (301, 302, 303, 307, 308):
        resp.headers['Cache-Control'] = 'no-store'
    return resp

@app.get('/join/<team>/<code>')
def join_page(team, code):
    if not DATA['room'] or DATA['room']['codes'].get(team) != code:
        return 'رابط الفريق غير صالح أو انتهت صلاحيته. امسح الباركود الجديد من القائد.', 404, {'Content-Type':'text/plain; charset=utf-8'}
    return send_from_directory(ROOT, 'player.html')

@app.get('/api/config')
def config():
    if not admin():
        return err('خاص بالقائد', 403)
    with LOCK:
        if not DATA['room']:
            return err('أنشئ الغرفة أولًا', 409)
        origin = PUBLIC or request.host_url.rstrip('/')
        return jsonify(room=dict(name=DATA['room']['name'], leader=DATA['room']['leader']),
                       urls={t: f'{origin}/join/{t}/{c}' for t,c in DATA['room']['codes'].items()})

@app.get('/roster')
@app.get('/roster/<team>/<code>')
def roster_page(team=None, code=None):
    return send_from_directory(ROOT, 'roster.html')

def recent_cards():
    now = time.time()
    return [e for e in DATA['cardEvents'] if e['expires'] > now]

@app.get('/api/roster')
def roster_data():
    with LOCK:
        p = DATA['players'].get(token())
        if not DATA['room'] or (not admin() and (not p or p['status'] != 'accepted')):
            return err('قائمة اللاعبين متاحة بعد قبول طلب الانضمام.', 403)
        now = time.time()
        if p and p['status'] == 'accepted':
            p['seen'] = now; persist()
        members = [dict(name=v['name'], team=v['team'], online=now-v.get('seen',0) <= 20) for v in DATA['players'].values() if v['status'] == 'accepted']
        return jsonify(room=dict(name=DATA['room']['name'], leader=DATA['room']['leader']), players=members, cardEvents=recent_cards())

@app.get('/api/invite/<team>/<code>')
def invite(team, code):
    with LOCK:
        if not DATA['room'] or DATA['room']['codes'].get(team) != code:
            return err('رابط الفريق غير صالح', 404)
        return jsonify(room=dict(name=DATA['room']['name'], leader=DATA['room']['leader']), team=team)

@app.get('/api/player')
def player_status():
    with LOCK:
        harf_tick()
        p = DATA['players'].get(token())
        if not p:
            return err('أعد فتح رابط الدعوة وسجّل من جديد', 403)
        if p['status'] == 'accepted':
            p['seen'] = time.time()
            persist()
        hv = harf_view() if p['status'] == 'accepted' else None
        return jsonify(status=p['status'], name=p['name'], team=p['team'],
                       score=DATA['score'], harf=hv, cardEvents=recent_cards() if p['status']=='accepted' or p.get('cardKicked') else [], cardKicked=bool(p.get('cardKicked')),
                       room=DATA['room'] and dict(name=DATA['room']['name'], leader=DATA['room']['leader']))

@app.post('/api/sync')
def sync():
    if not admin():
        return err('خاص بالقائد', 403)
    with LOCK:
        harf_tick()
        return jsonify(revision=0, harf=harf_view(True), score=DATA['score'], onlineCount=sum(1 for v in DATA['players'].values() if v['status']=='accepted' and time.time()-v.get('seen',0) <= 20), players=[dict(id=v['id'], name=v['name'], team=v['team'], status=v['status'], cards=v.get('cards', 0), cardKicked=bool(v.get('cardKicked'))) for v in DATA['players'].values()], cardEvents=recent_cards())

@app.get('/api/match')
def match():
    if not admin():
        return err('خاص بالقائد', 403)
    with LOCK:
        harf_tick()
        players = [dict(id=v['id'], name=v['name'], team=v['team'], status=v['status'], cards=v.get('cards', 0), cardKicked=bool(v.get('cardKicked'))) for v in DATA['players'].values()]
        return jsonify(room=DATA['room'] and dict(name=DATA['room']['name'], leader=DATA['room']['leader']),
                       score=DATA['score'], harf=harf_view(True), players=players,
                       bankSizes={k: len(v) for k,v in DATA['bank'].items()}, history=DATA['history'][-20:])

@app.post('/api/<action>')
def action(action):
    if action not in ('join','harf_123111harf-answer') and not admin():
        return err('خاص بالقائد', 403)
    j = request.get_json(silent=True) or {}
    with LOCK:
        harf_tick()
        if action == 'join':
            room = DATA['room']
            if not room:
                return err('ما فيه غرفة مفتوحة الآن. جرّب بعد ما يفتح المدير الغرفة.', 409)
            t, code, name = j.get('team'), j.get('code'), j.get('name')
            if t not in ('a','b') or not isinstance(code, str) or not secrets.compare_digest(code.encode(), room['codes'][t].encode()):
                return err('رمز الفريق غير صالح', 403)
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 25:
                return err('اكتب اسمًا من ١ إلى ٢٥ حرفًا', 400)
            if sum(1 for v in DATA['players'].values() if v['status'] == 'accepted') >= 60:
                return err('الغرفة ممتلئة', 409)
            key = secrets.token_urlsafe(24)
            DATA['players'][key] = dict(id=secrets.token_hex(8), name=name.strip(), team=t, status='pending', seen=0, sent=0)
            persist()
            return jsonify(token=key, room=dict(name=room['name'], leader=room['leader']))
        if action == 'yellow-card':
            expected = j.get('expected')
            if type(expected) is not int or expected not in (0, 1, 2):
                return err('حدّث قائمة اللاعبين قبل إعطاء الكرت', 400)
            p = next((v for v in DATA['players'].values() if v['id'] == j.get('id')), None)
            if not p or p['status'] != 'accepted' or p.get('cards', 0) != expected:
                return err('تغيّرت حالة اللاعب. اختره من جديد.', 409)
            count = expected + 1
            p['cards'] = count
            if count == 3:
                p['status'] = 'kicked'
                p['cardKicked'] = True
            event = dict(id=secrets.token_hex(12), name=p['name'], team=p['team'], count=count,
                         expires=time.time()+30)
            DATA['cardEvents'] = (DATA['cardEvents'] + [event])[-30:]
            log(('كرت أصفر' if count == 1 else 'كرت أخضر — إنذار ما قبل الأخير' if count == 2 else 'كرت أحمر — طرد تلقائي') + ': ' + p['name'])
            persist()
            return jsonify(ok=True, event=event)
        if action == 'undo-card':
            pid = j.get('id') or None
            events = [e for e in DATA['cardEvents'] if e.get('kind') != 'var']
            if pid:
                target = next((v for v in DATA['players'].values() if v['id'] == pid), None)
                if not target:
                    return err('اللاعب غير موجود', 404)
                ev = next((e for e in reversed(events) if e['name'] == target['name'] and e['team'] == target['team']), None)
            else:
                ev = events[-1] if events else None
                target = next((v for v in DATA['players'].values() if v['name'] == ev['name'] and v['team'] == ev['team']), None) if ev else None
            if not ev or not target or target.get('cards', 0) < 1:
                return err('ما فيه كرت مرسوم لإلغائه', 409)
            DATA['cardEvents'].remove(ev)
            target['cards'] = ev['count'] - 1
            if ev['count'] == 3 and target['status'] == 'kicked':
                target['status'] = 'accepted'
                target.pop('cardKicked', None)
            var = dict(id=secrets.token_hex(12), kind='var', name=target['name'], team=target['team'],
                       count=target['cards'], expires=time.time() + 8)
            DATA['cardEvents'] = (DATA['cardEvents'] + [var])[-30:]
            log('ترجعة VAR — إلغاء كرت: ' + target['name'] + ' (الرصيد ' + str(target['cards']) + ')')
            persist()
            return jsonify(ok=True, event=var)
        if action == 'decide':
            decision = j.get('decision') or j.get('action')
            for v in DATA['players'].values():
                if v['id'] == j.get('id') and ((v['status'] == 'pending' and decision in ('accepted','rejected')) or (v['status'] == 'accepted' and decision == 'kicked')):
                    v['status'] = decision
                    log(('قبول' if decision=='accepted' else 'رفض' if decision=='rejected' else 'طرد') + ': ' + v['name'])
                    persist()
                    return jsonify(ok=True)
            return err('الطلب تغيّر بالفعل', 409)
        if action == 'harf_123111harf-start':
            if not any(v['status'] == 'accepted' and time.time()-v.get('seen',0) <= 20 for v in DATA['players'].values()):
                return err('لازم يكون فيه لاعب واحد على الأقل مقبول ومتصل.', 409)
            try:
                seconds = int(j.get('seconds') or 30)
            except (TypeError, ValueError):
                return err('وقت السؤال لازم رقم', 400)
            if not 10 <= seconds <= 300:
                return err('وقت السؤال من ١٠ إلى ٣٠٠ ثانية', 400)
            harf_new(seconds)
            return jsonify(ok=True, harf=harf_view(True))
        if action == 'harf_123111harf-close':
            h = DATA['harf']
            if h and h['phase'] in ('count','question'):
                h['phase'] = 'revealed'
                log('أظهر القائد الحل: ' + h['full'])
                persist()
            return jsonify(ok=True, harf=harf_view(True))
        if action == 'harf_123111harf-answer':
            p = DATA['players'].get(token())
            if not p or p['status'] != 'accepted':
                return err('المشاركة تتطلب موافقة القائد', 403)
            h = DATA['harf']
            harf_tick()
            if not h or h['phase'] != 'question':
                return err('ما فيه سؤال جاري الآن', 409)
            if time.time() >= h['endsAt']:
                h['phase'] = 'revealed'; persist()
                return err('انتهى وقت السؤال', 409)
            if j.get('roundId') is not None and j['roundId'] != (h.get('soundId') or str(h['round'])):
                return err('تغيّرت الجولة. أرسل إجابتك للجولة الحالية.', 409)
            now = time.monotonic()
            if now - p.get('sent', 0) < .4:
                return err('انتظر لحظة ثم حاول مرة ثانية', 429)
            p['sent'] = now
            letter = str(j.get('letter') or '').strip()
            if not letter:
                return err('اكتب الحرف الناقص', 400)
            h.setdefault('attempts', {'a':5,'b':5})
            if h['attempts'].get(p['team'], 0) <= 0:
                return err('نفدت محاولات فريقك (٥ محاولات للجولة). انتظروا فريق الخصم.', 409)
            h['attempts'][p['team']] -= 1
            if h['attempts']['a'] <= 0 and h['attempts']['b'] <= 0 and norm(letter[:1]) != h['answer']:
                h['phase'] = 'revealed'
                log('نفدت محاولات الفريقين — الحل: ' + h['full'])
                persist()
                return jsonify(correct=False, attemptsLeft=0, exhausted=True, soundId=h.get('soundId') or str(h['round']))
            if norm(letter[:1]) == h['answer']:
                h['winner'] = dict(name=p['name'], team=p['team'])
                h['phase'] = 'revealed'
                DATA['score'][p['team']] += 10
                log('⚡ أسرع إجابة: ' + p['name'] + ' — فريق ' + ('أ' if p['team']=='a' else 'ب') + ' (+10)')
                persist()
                return jsonify(correct=True, attemptsLeft=h['attempts'][p['team']], harf=harf_view())
            persist()
            return jsonify(correct=False, attemptsLeft=h['attempts'][p['team']], soundId=h.get('soundId') or str(h['round']))
        if action == 'add-word':
            kind = j.get('kind')
            text = str(j.get('text') or '').strip()
            if kind not in ('word','proverb'):
                return err('اختر كلمة أو مثل', 400)
            text, sep, hint = text.partition('|')
            text, hint = text.strip(), hint.strip()
            if not 2 <= len(text) <= 80:
                return err('اكتب نصًا من ٢ إلى ٨٠ حرفًا', 400)
            if not re.fullmatch(r'[ء-غف-يٱ]+(?: [ء-غف-يٱ]+)*', text) or (kind == 'word' and ' ' in text):
                return err('اكتب النص بحروف عربية بلا رموز أو تشكيل', 400)
            if any(bank_key(text) == bank_key(x['t']) for x in DATA['bank'][kind]):
                return err('هذا النص موجود في القائمة بالفعل', 409)
            DATA['bank'][kind].append(dict(t=text, h=hint))
            persist()
            return jsonify(ok=True, sizes={k: len(v) for k,v in DATA['bank'].items()})
        if action == 'score':
            t = j.get('team')
            if t not in ('a','b'):
                return err('اختر فريق أ أو ب', 400)
            try:
                delta = int(j.get('delta'))
            except (TypeError, ValueError):
                return err('النقاط لازم رقم', 400)
            DATA['score'][t] = max(0, DATA['score'][t] + delta)
            persist()
            return jsonify(ok=True, score=DATA['score'])
        if action == 'reset-match':
            DATA['score'] = {'a':0,'b':0}
            DATA['harf'] = None
            DATA['round'] = 0
            log('بدء مباراة جديدة — تصفير النقاط')
            persist()
            return jsonify(ok=True)
    return err('الرابط غير متاح', 404)


def err(msg, status):
    return jsonify(error=msg), status

def admin():
    cookie = request.cookies.get(COOKIE, '')
    return bool(PASSWORD and cookie and secrets.compare_digest(cookie.encode(), SESSION.encode()))

def token():
    bearer = request.headers.get('Authorization', '')
    return bearer[7:] if bearer.startswith('Bearer ') else ''

def log(text):
    DATA['history'].append(dict(ts=round(time.time()), text=text))
    DATA['history'] = DATA['history'][-60:]

def chars_real(text, pos):
    return text[pos]

LOGIN = '''<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>لعبة الحرف الناقص — دخول الإدارة</title><style>*{box-sizing:border-box}body{background:#081b42;color:#f2f7ff;font:18px system-ui;margin:0;padding:1rem}main{max-width:28rem;margin:10vh auto;background:#12294f;padding:1.5rem;border:1px solid #3977ab;border-radius:16px}input,button{box-sizing:border-box;width:100%;padding:.7rem;margin:.4rem 0;font:inherit;border-radius:9px;border:1px solid #8292bd;background:#0a1e3f;color:#fff}button{background:#e6fa88;color:#11182e;border:0;font-weight:bold}a{color:#9fd0ff}</style><main><h1>لعبة الحرف الناقص</h1><p>دخول الإدارة</p>{% if note %}<p role="alert" style="color:#ffb3ab">{{ note }}</p>{% endif %}<form method="post" action="/admin"><label>اسم المستخدم<input name="username" required autocomplete="username" maxlength="100"></label><label>كلمة المرور<input type="password" name="key" required autocomplete="current-password" maxlength="256"></label><button>دخول الإدارة</button></form><p><a href="/">الرجوع إلى تسجيل اللاعبين</a></p></main></html>'''

SETUP = '''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>إنشاء الغرفة — لعبة الحرف الناقص</title><style>*{box-sizing:border-box}body{background:#081b42;color:#f2f7ff;font:18px system-ui;margin:0;padding:1rem}main{max-width:29rem;margin:7vh auto;background:#12294f;padding:1.5rem;border:1px solid #3977ab;border-radius:16px}input,button{display:block;width:100%;padding:.7rem;margin:.4rem 0 1rem;font:inherit;border-radius:9px;border:1px solid #8292bd;background:#0a1e3f;color:#fff}button{background:#e6fa88;color:#11182e;border:0;font-weight:bold;cursor:pointer}{% if note %}<p role="alert" style="color:#ffb3ab">{{ note }}</p>{% endif %}</style><main><h1>أنشئ غرفة اللعبة</h1><p>اكتب اسمك واسم الغرفة. بعدها يظهر باركود فريق أ وباركود فريق ب.</p><form method="post" action="/setup"><label>اسم القائد<input name="leader" maxlength="30" required value="{{ leader }}"></label><label>اسم الغرفة<input name="room" maxlength="40" required value="{{ room }}"></label><button>إنشاء الغرفة</button></form></main></html>'''


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '5000')))

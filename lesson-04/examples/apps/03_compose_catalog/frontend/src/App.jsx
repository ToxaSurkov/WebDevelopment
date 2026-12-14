import {useEffect, useRef, useState} from 'react';

const ENABLE_JOBS = true;
async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(`HTTP ${response.status}: ${typeof body.detail === 'string' ? body.detail : 'ошибка запроса'}`);
  }
  return response.status === 204 ? null : response.json();
}
const json = body => ({method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});

export default function App() {
  const [items, setItems] = useState([]), [query, setQuery] = useState('');
  const [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const [job, setJob] = useState(null), [mode, setMode] = useState('');
  const [text, setText] = useState('Визуализация научных данных и разработка интерфейсов');
  const [form, setForm] = useState({title:'', year:2026, topic:''});
  const [path, setPath] = useState(window.location.pathname);
  const poll = useRef(null);
  const analysisSection = useRef(null), analysisInput = useRef(null);
  const [selectedPublication, setSelectedPublication] = useState(null);
  const stopPolling = () => { clearInterval(poll.current); poll.current = null; };
  async function load(q = query) {
    try { setError(''); setItems(await request('/api/publications?q='+encodeURIComponent(q))); }
    catch(e) { setError(e.message); }
  }
  useEffect(() => {
    load('');
    const onPop = () => setPath(window.location.pathname);
    window.addEventListener('popstate', onPop);
    return () => { stopPolling(); window.removeEventListener('popstate', onPop); };
  }, []);
  function navigate(event, url) {
    event.preventDefault(); history.pushState({}, '', url); setPath(url);
  }
  async function create(event) {
    event.preventDefault(); setBusy(true); setError('');
    try { await request('/api/publications',json(form)); setForm({title:'',year:2026,topic:''}); await load(); }
    catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  async function remove(id) {
    try { await request('/api/publications/'+id,{method:'DELETE'}); await load(); }
    catch(e) { setError(e.message); }
  }
  function selectForAnalysis(item) {
    setText(item.title);
    setSelectedPublication(item);
    analysisSection.current?.scrollIntoView({behavior:'smooth', block:'start'});
    analysisInput.current?.focus({preventScroll:true});
  }
  async function analyze(kind) {
    stopPolling(); setError(''); setBusy(true); setJob(null); setMode(kind);
    try {
      const endpoint = kind === 'HTTP' ? '/api/analyze' : kind === 'Celery' ? '/api/jobs' : '/api/background-jobs';
      const answer = await request(endpoint,json({text}));
      if (kind === 'HTTP') { setJob({state:'SUCCESS',result:answer}); return; }
      setJob({...answer,state:'PENDING'});
      poll.current = setInterval(async () => {
        try {
          const status = await request(endpoint+'/'+answer.task_id); setJob(status);
          if (['SUCCESS','FAILURE'].includes(status.state)) stopPolling();
        } catch(e) { stopPolling(); setError(e.message); }
      },1000);
    } catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  return <main>
    <header><p className="meta">ЗАНЯТИЕ 04 · КАТАЛОГ ПУБЛИКАЦИЙ</p><h1>Научные публикации</h1>
      <p>React отображает данные, FastAPI обрабатывает запросы, база хранит записи.</p>
      <nav><a href="/" onClick={e=>navigate(e,'/')}>Каталог</a><a href="/about" onClick={e=>navigate(e,'/about')}>О примере</a><a href="/docs" target="_blank" rel="noreferrer">API</a></nav>
    </header>
    {error && <p className="error" role="alert">{error}</p>}
    {path === '/about' ? <section><h2>О примере</h2><p>Путь /about обрабатывает React. Обновите страницу: HTTP-сервер должен вернуть index.html для этого пути.</p><p>Данные синтетические. Это локальная учебная демонстрация.</p></section> : <>
      <div className="grid"><section><h2>Каталог</h2>
        <form onSubmit={e=>{e.preventDefault();load();}}><label>Поиск<input value={query} onChange={e=>setQuery(e.target.value)}/></label><button>Найти</button></form>
        <p role="status">Получено записей: {items.length}</p>
        {items.map(item=><article key={item.id} className={selectedPublication?.id === item.id ? 'publication-selected' : ''}><p className="meta">#{item.id} · {item.year} · {item.topic}</p><h3>{item.title}</h3>
          <button onClick={()=>remove(item.id)}>Удалить</button>{ENABLE_JOBS && <button type="button" aria-pressed={selectedPublication?.id === item.id} onClick={()=>selectForAnalysis(item)}>{selectedPublication?.id === item.id ? 'Выбрано для анализа' : 'Выбрать для анализа'}</button>}</article>)}
      </section><section><h2>Добавить публикацию</h2><form onSubmit={create}>
        <label>Название<input required minLength={3} maxLength={160} value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/></label>
        <label>Тема<input required minLength={2} maxLength={70} value={form.topic} onChange={e=>setForm({...form,topic:e.target.value})}/></label>
        <label>Год<input type="number" min={1900} max={2100} required value={form.year} onChange={e=>setForm({...form,year:Number(e.target.value)})}/></label>
        <button disabled={busy}>Создать</button></form></section></div>
      {ENABLE_JOBS && <section ref={analysisSection} className="analysis-panel"><h2>Анализ текста</h2>
        {selectedPublication && <p className="selection-note" role="status">Выбрана публикация #{selectedPublication.id}: «{selectedPublication.title}». Название подставлено в поле. Для запуска выберите HTTP, BackgroundTasks или Celery.</p>}
        <label>Текст<input ref={analysisInput} maxLength={10000} value={text} onChange={e=>{setText(e.target.value); setSelectedPublication(null);}}/></label>
        {['HTTP','BackgroundTasks','Celery'].map(kind=><button disabled={busy || !text.trim()} key={kind} onClick={()=>analyze(kind)}>{kind}</button>)}
        <p>HTTP ждёт результат; BackgroundTasks и Celery возвращают ID задачи. Статус обновляется раз в секунду.</p>
        {job && <div role="status"><strong>{mode}: {job.state}</strong><pre>{JSON.stringify(job,null,2)}</pre></div>}
      </section>}
    </>}
    <footer>DevTools → Network: HTML, JS/CSS и запросы /api/…</footer>
  </main>;
}

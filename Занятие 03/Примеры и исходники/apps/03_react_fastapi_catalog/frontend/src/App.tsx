import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { api, apiError } from './api/client';
import type { Publication, PublicationCreate } from './api/client';

const database = import.meta.env.MODE === 'postgres' ? 'PostgreSQL' : 'SQLite';

type CreateAttempt = { key: string; body: PublicationCreate };

export default function App() {
  const [items, setItems] = useState<Publication[]>([]);
  const [query, setQuery] = useState('');
  const [year, setYear] = useState('');
  const [title, setTitle] = useState('');
  const [topic, setTopic] = useState('');
  const [newYear, setNewYear] = useState('2026');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [createError, setCreateError] = useState('');
  const [createAttempt, setCreateAttempt] = useState<CreateAttempt | null>(null);
  const retry = createAttempt &&
    createAttempt.body.title === title &&
    createAttempt.body.topic === topic &&
    createAttempt.body.year === Number(newYear)
    ? createAttempt
    : null;

  function showError(cause: unknown) {
    setError(cause instanceof Error ? cause.message : 'Ошибка запроса');
  }

  async function loadPublications(q = query, y = year) {
    setLoading(true);
    setError('');
    try {
      const { data, error, response } = await api.GET('/api/publications', {
        params: { query: {
          limit: 100,
          q: q.trim() || undefined,
          year: y ? Number(y) : undefined,
        } },
      });
      if (data === undefined) throw apiError(response, error);
      setItems(data);
    } catch (cause) { showError(cause); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    // Первый GET после открытия страницы. Двойной запрос возможен в dev при StrictMode.
    loadPublications('', '');
  }, []);

  async function addPublication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setCreateError('');
    setNotice('');
    try {
      const attempt = retry ?? {
        key: crypto.randomUUID(),
        body: { title, topic, year: Number(newYear) },
      };
      // Сохраняем ключ до отправки: сервер мог выполнить запрос, даже если ответ потерялся.
      setCreateAttempt(attempt);
      const { data, error, response } = await api.POST('/api/publications', {
        params: { header: { 'Idempotency-Key': attempt.key } },
        body: attempt.body,
      });
      if (data === undefined) throw apiError(response, error);
      setCreateAttempt(null);
      setNotice(`Создана запись #${data.id} (HTTP ${response.status})`);
      setTitle(''); setTopic('');
      await loadPublications();
    } catch (cause) {
      setCreateError(cause instanceof Error ? cause.message : 'Ошибка создания записи');
    }
    finally { setSaving(false); }
  }

  async function removePublication(id: number) {
    setSaving(true); setError(''); setNotice('');
    try {
      const { error, response } = await api.DELETE('/api/publications/{publication_id}', {
        params: { path: { publication_id: id } },
      });
      if (!response.ok) throw apiError(response, error);
      setNotice(`Удалена запись #${id} (HTTP ${response.status})`);
      await loadPublications();
    } catch (cause) { showError(cause); }
    finally { setSaving(false); }
  }

  return <div className="shell">
    <header><div className="eyebrow">ЗАНЯТИЕ 03 · FULL STACK</div><h1>Научные публикации</h1><p>React показывает интерфейс. FastAPI отвечает на HTTP-запросы. {database} хранит записи.</p></header>
    <div className="architecture"><span>React · :{window.location.port}</span><b>HTTP / JSON</b><span>FastAPI · :{__BACKEND_PORT__}</span><b>SQL</b><span>{database}</span></div>
    <main className="layout">
      <section className="panel"><h2>Каталог</h2><div className="filters"><label>Поиск<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Тема или название" /></label><label>Год<select value={year} onChange={e=>setYear(e.target.value)}><option value="">Любой</option>{[2026,2025,2024,2023].map(y=><option key={y}>{y}</option>)}</select></label><button type="button" onClick={()=>loadPublications()} disabled={loading}>Найти</button></div>
        <div className="status">{loading ? 'Загрузка данных с backend…' : `Получено записей: ${items.length}`}</div>
        {error && <div className="error" role="alert">{error}<div><button type="button" onClick={()=>loadPublications()}>Повторить запрос</button></div></div>}
        {notice && <div className="notice" role="status">{notice}</div>}
        {!loading && items.length === 0 && !error && <div className="empty">Ничего не найдено. Измените фильтры и повторите поиск.</div>}
        <div className="cards">{items.map(item=><article className="card" key={item.id}><div className="card-meta">#{item.id} · {item.year} · {item.topic}</div><h3>{item.title}</h3><button type="button" onClick={()=>removePublication(item.id)} disabled={saving}>Удалить</button></article>)}</div>
      </section>
      <aside className="panel">
        <h2>Добавить публикацию</h2>
        <p className="muted">Форма отправит POST с JSON. После успешного ответа каталог обновится.</p>
        <form onSubmit={addPublication}>
          <label>Название<input disabled={saving} required minLength={3} maxLength={160} value={title} onChange={e => setTitle(e.target.value)} placeholder="Например: Веб-инструменты" /></label>
          <label>Тема<input disabled={saving} required minLength={2} maxLength={70} value={topic} onChange={e => setTopic(e.target.value)} placeholder="Разработка" /></label>
          <label>Год<input disabled={saving} required type="number" min={1900} max={2100} value={newYear} onChange={e => setNewYear(e.target.value)} /></label>
          <button disabled={saving} type="submit">
            {saving ? 'Отправляем…' : retry ? 'Повторить создание' : 'Создать запись'}
          </button>
        </form>
        {createError && <div className="error" role="alert">
          {createError}
          {retry && <div>Та же форма отправится с прежним ключом.</div>}
        </div>}
        <div className="hint"><strong>Попробуйте:</strong> остановить backend, выполнить поиск, затем запустить backend снова и повторить запрос.</div>
      </aside>
    </main>
    <footer>Откройте DevTools → Network → Fetch/XHR и посмотрите Method, Status, Request Payload и Response.</footer>
  </div>;
}

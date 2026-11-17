import * as store from './store.js';
import { icon } from './icons.js';
import { esc } from './ui.js';

let card;

function render() {
  const todos = store.get('todos');
  const left = todos.filter((t) => !t.done).length;
  const done = todos.length - left;
  const focused = document.activeElement?.id === 'todoInput';

  card.innerHTML = `
    <div class="card__head">
      ${icon('task', 20)}
      <h2 class="card__title">To‑do</h2>
      <span class="card__meta">${todos.length ? `${left} left` : ''}</span>
    </div>
    <form class="todo__add" autocomplete="off">
      <input id="todoInput" class="field field--pill" name="text" placeholder="Add a task" maxlength="140" aria-label="New task">
      <button class="icon-btn icon-btn--filled ripple" aria-label="Add task" title="Add task">${icon('add', 20)}</button>
    </form>
    <ul class="todo__list">
      ${
        todos.length
          ? todos
              .map((t) => `
        <li class="todo${t.done ? ' is-done' : ''}" data-id="${t.id}">
          <label class="checkbox">
            <input type="checkbox" ${t.done ? 'checked' : ''} aria-label="Done: ${esc(t.text)}">
            <span class="checkbox__box">${icon('check', 16)}</span>
          </label>
          <span class="todo__text">${esc(t.text)}</span>
          <button class="icon-btn icon-btn--xs todo__del ripple" aria-label="Delete task" title="Delete">${icon('close', 16)}</button>
        </li>`)
              .join('')
          : '<li class="todo__empty">Nothing on your list yet. Type a task above and press Enter.</li>'
      }
    </ul>
    ${done ? `<button class="btn btn--text btn--sm ripple todo__clear">Clear ${done} completed</button>` : ''}`;
  if (focused) card.querySelector('#todoInput').focus();
}

function update(fn) {
  store.set('todos', fn(structuredClone(store.get('todos'))));
}

export function initTodo() {
  card = document.getElementById('todoWidget');
  card.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = e.target.text.value.trim();
    if (!text) return;
    update((l) => [...l, { id: Date.now().toString(36), text, done: false }]);
  });
  card.addEventListener('change', (e) => {
    const id = e.target.closest('.todo')?.dataset.id;
    if (id) update((l) => l.map((t) => (t.id === id ? { ...t, done: e.target.checked } : t)));
  });
  card.addEventListener('click', (e) => {
    if (e.target.closest('.todo__del')) {
      const id = e.target.closest('.todo').dataset.id;
      update((l) => l.filter((t) => t.id !== id));
    } else if (e.target.closest('.todo__clear')) {
      update((l) => l.filter((t) => !t.done));
    }
  });
  render();
  store.on('todos', render);
  store.on('*', (p) => p === '*' && render());
}

import { addTask, filterTasks, initialTasks, toggleTask } from '/src/tasks.js';

const storageKey = 'teampulse.tasks.v1';
const taskList = document.querySelector('#task-list');
const taskForm = document.querySelector('#task-form');
const taskTitle = document.querySelector('#task-title');
const taskTeam = document.querySelector('#task-team');
const teamFilter = document.querySelector('#team-filter');
const emptyState = document.querySelector('#empty-state');
const filteredEmptyState = document.querySelector('#filtered-empty-state');
let tasks = loadTasks();

function loadTasks() {
  try {
    const saved = localStorage.getItem(storageKey);
    if (!saved) return initialTasks.map((task) => ({ ...task }));

    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) return initialTasks.map((task) => ({ ...task }));

    return parsed.filter((task) =>
      task &&
      typeof task.id === 'string' &&
      typeof task.title === 'string' &&
      typeof task.team === 'string' &&
      typeof task.done === 'boolean' &&
      typeof task.priority === 'string'
    );
  } catch {
    return initialTasks.map((task) => ({ ...task }));
  }
}

function saveTasks() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(tasks));
    return true;
  } catch {
    showMessage('Your browser could not save this change. It may be lost after refresh.');
    return false;
  }
}

function showMessage(message) {
  const messageElement = document.querySelector('#app-message');
  messageElement.textContent = message;
  messageElement.hidden = false;
}

function render() {
  taskList.replaceChildren();
  const visibleTasks = filterTasks(tasks, teamFilter.value);
  const completedCount = tasks.filter((task) => task.done).length;
  document.querySelector('#total-count').textContent = String(tasks.length);
  document.querySelector('#open-count').textContent = String(tasks.length - completedCount);
  document.querySelector('#done-count').textContent = String(completedCount);
  document.querySelector('#task-count-label').textContent = `${visibleTasks.length} ${visibleTasks.length === 1 ? 'task' : 'tasks'}`;
  emptyState.hidden = tasks.length !== 0;
  filteredEmptyState.hidden = tasks.length === 0 || visibleTasks.length !== 0;

  for (const task of visibleTasks) {
    const item = document.createElement('li');
    item.className = `task-item${task.done ? ' is-done' : ''}`;

    const check = document.createElement('button');
    check.className = 'task-check';
    check.type = 'button';
    check.setAttribute('aria-label', `${task.done ? 'Reopen' : 'Complete'}: ${task.title}`);
    check.setAttribute('aria-pressed', String(task.done));
    check.textContent = task.done ? '✓' : '';
    check.addEventListener('click', () => {
      tasks = toggleTask(tasks, task.id);
      saveTasks();
      render();
    });

    const main = document.createElement('div');
    main.className = 'task-main';
    const title = document.createElement('span');
    title.className = 'task-title';
    title.textContent = task.title;
    const meta = document.createElement('div');
    meta.className = 'task-meta';
    const team = document.createElement('span');
    team.textContent = task.team;
    const priority = document.createElement('span');
    priority.className = `priority ${task.priority.toLowerCase()}`;
    priority.textContent = task.priority;
    meta.append(team, priority);
    main.append(title, meta);
    item.append(check, main);
    taskList.append(item);
  }
}

teamFilter.addEventListener('change', render);

taskForm.addEventListener('submit', (event) => {
  event.preventDefault();
  try {
    tasks = addTask(tasks, taskTitle.value, taskTeam.value);
    saveTasks();
    taskForm.reset();
    taskTitle.focus();
    document.querySelector('#app-message').hidden = true;
    render();
  } catch (error) {
    taskTitle.setCustomValidity(error.message);
    taskTitle.reportValidity();
  }
});

taskTitle.addEventListener('input', () => taskTitle.setCustomValidity(''));
render();

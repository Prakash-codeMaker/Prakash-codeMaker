export const TEAMS = Object.freeze(['Engineering', 'Design', 'Support']);

export const initialTasks = Object.freeze([
  Object.freeze({ id: 'T-101', title: 'Review the new account settings flow', team: 'Engineering', priority: 'High', done: false }),
  Object.freeze({ id: 'T-102', title: 'Update the onboarding illustrations', team: 'Design', priority: 'Medium', done: false }),
  Object.freeze({ id: 'T-103', title: 'Reproduce the CSV export issue', team: 'Support', priority: 'High', done: true }),
  Object.freeze({ id: 'T-104', title: 'Add empty-state copy to the dashboard', team: 'Design', priority: 'Low', done: false }),
  Object.freeze({ id: 'T-105', title: 'Document the release checklist', team: 'Engineering', priority: 'Medium', done: false })
]);

export function filterTasks(tasks, team) {
  if (team === 'All teams') return [...tasks];
  if (!TEAMS.includes(team)) return [];
  return tasks.filter((task) => task.team === team);
}

const MAX_TITLE_LENGTH = 90;

export function addTask(tasks, title, team = 'Engineering') {
  const cleanTitle = String(title).trim();
  if (!cleanTitle) throw new Error('Task title cannot be empty.');
  if (cleanTitle.length > MAX_TITLE_LENGTH) {
    throw new Error(`Task title cannot exceed ${MAX_TITLE_LENGTH} characters.`);
  }
  if (!TEAMS.includes(team)) throw new Error('Choose a valid team.');

  const id = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

  return [
    ...tasks,
    {
      id: `T-${id}`,
      title: cleanTitle,
      team,
      priority: 'Medium',
      done: false
    }
  ];
}

export function toggleTask(tasks, taskId) {
  return tasks.map((task) =>
    task.id === taskId ? { ...task, done: !task.done } : task
  );
}

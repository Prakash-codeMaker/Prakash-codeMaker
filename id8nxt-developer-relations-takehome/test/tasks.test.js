import test from 'node:test';
import assert from 'node:assert/strict';
import { addTask, filterTasks, initialTasks, TEAMS, toggleTask } from '../src/tasks.js';

const sample = [
  { id: 'T-1', title: 'Write release notes', team: 'Engineering', priority: 'Medium', done: false },
  { id: 'T-2', title: 'Review support themes', team: 'Support', priority: 'High', done: true }
];

test('filterTasks returns a new array containing all tasks for All teams', () => {
  const result = filterTasks(sample, 'All teams');
  assert.deepEqual(result, sample);
  assert.notEqual(result, sample);
  assert.equal(result[0], sample[0]);
});

for (const team of TEAMS) {
  test(`filterTasks returns matching tasks for ${team}`, () => {
    const tasks = [...sample, { id: 'T-3', title: 'Create a design brief', team: 'Design', priority: 'Low', done: false }];
    const result = filterTasks(tasks, team);
    assert.ok(result.every((task) => task.team === team));
    assert.deepEqual(result, tasks.filter((task) => task.team === team));
  });
}

test('filterTasks handles empty input and teams with no matches', () => {
  assert.deepEqual(filterTasks([], 'All teams'), []);
  assert.deepEqual(filterTasks([], 'Design'), []);
  assert.deepEqual(filterTasks(sample, 'Design'), []);
});

test('filterTasks returns no tasks for an unsupported team', () => {
  assert.deepEqual(filterTasks(sample, 'Finance'), []);
});

test('filterTasks preserves task order and does not mutate the list or its tasks', () => {
  const tasks = [
    { id: 'T-1', team: 'Design' },
    { id: 'T-2', team: 'Engineering' },
    { id: 'T-3', team: 'Design' }
  ];
  const originalList = [...tasks];
  const result = filterTasks(tasks, 'Design');
  assert.deepEqual(result.map((task) => task.id), ['T-1', 'T-3']);
  assert.notEqual(result, tasks);
  assert.deepEqual(tasks, originalList);
  assert.ok(tasks.every((task, index) => task === originalList[index]));
});

test('the starter data contains only supported teams', () => {
  assert.equal(initialTasks.length, 5);
  assert.ok(initialTasks.every((task) => TEAMS.includes(task.team)));
});

test('addTask trims the title and leaves the original list unchanged', () => {
  const result = addTask(sample, '  Check the dashboard  ', 'Design');
  assert.equal(result.length, 3);
  assert.equal(result[2].title, 'Check the dashboard');
  assert.equal(result[2].team, 'Design');
  assert.equal(result[2].done, false);
  assert.equal(sample.length, 2);
});

test('addTask defaults to Engineering', () => {
  const result = addTask(sample, 'Write a runbook');
  assert.equal(result[2].team, 'Engineering');
});

test('addTask rejects a blank title', () => {
  assert.throws(() => addTask(sample, '   '), /cannot be empty/i);
});

test('addTask rejects a title longer than 90 characters', () => {
  assert.throws(() => addTask(sample, 'x'.repeat(91)), /90 characters/i);
});

test('addTask rejects an unsupported team', () => {
  assert.throws(() => addTask(sample, 'Ship a feature', 'Finance'), /valid team/i);
});

test('toggleTask returns a new list and changes only the matching task', () => {
  const result = toggleTask(sample, 'T-1');
  assert.notEqual(result, sample);
  assert.notEqual(result[0], sample[0]);
  assert.equal(result[0].done, true);
  assert.equal(result[1].done, true);
  assert.equal(sample[0].done, false);
});

test('toggleTask leaves the list unchanged when the ID is unknown', () => {
  const result = toggleTask(sample, 'missing');
  assert.deepEqual(result, sample);
  assert.notEqual(result, sample);
});

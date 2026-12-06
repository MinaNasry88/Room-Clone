// DOM layer: title, inventory, captions, hints, the letter, the ending.

import { sound } from './audio.js';
import { LETTER_LINES } from './textures.js';

const $ = (id) => document.getElementById(id);

export const ui = {
  game: null,
  slots: new Map(),
  _capTimer: 0,

  init(game) {
    this.game = game;
    $('back').addEventListener('click', () => game.back());
    $('hint').addEventListener('click', () => game.showHint());
    $('mute').addEventListener('click', () => {
      const off = !$('mute').classList.contains('off');
      $('mute').classList.toggle('off', off);
      sound.setMuted(off);
    });
    $('noteClose').addEventListener('click', () => game.closeNote());
    $('note').addEventListener('click', (e) => { if (e.target === $('note')) game.closeNote(); });
    $('inspectClose').addEventListener('click', () => game.closeInspect());
    $('again').addEventListener('click', () => { try { location.reload(); } catch (e) { /* sandboxed frame */ } });
    $('hintBox').addEventListener('click', () => this.hideHint());
    const sheet = $('note').querySelector('.sheet');
    sheet.innerHTML = LETTER_LINES.filter((l) => l[0]).map(([t, k]) => `<p class="${k === 1 ? 'salute' : k === 2 ? 'sign' : ''}">${t}</p>`).join('');
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') game.back();
      else if (e.key === 'h' || e.key === 'H') game.showHint();
      else if (e.key === 'l' || e.key === 'L') game.toggleLens();
    });
  },

  ready(onBegin) {
    const b = $('begin');
    b.textContent = 'Begin';
    b.disabled = false;
    b.addEventListener('click', () => {
      $('title').classList.remove('on');
      onBegin();
    }, { once: true });
  },

  loading(text) {
    $('begin').textContent = text;
  },

  hud(on) {
    $('hud').classList.toggle('on', on);
  },

  caption(text, dur = 5) {
    const c = $('caption');
    clearTimeout(this._capTimer);
    c.classList.remove('on');
    this._capTimer = setTimeout(() => {
      c.textContent = text;
      c.classList.add('on');
      this._capTimer = setTimeout(() => c.classList.remove('on'), dur * 1000);
    }, c.textContent ? 350 : 0);
  },

  showBack(on) {
    $('back').classList.toggle('on', on);
  },

  // ------------------------------------------------------------ inventory ---
  addItem(id, name, thumb, { tool = false } = {}) {
    const el = document.createElement('button');
    el.className = 'slot';
    el.title = name;
    el.setAttribute('aria-label', name);
    const img = document.createElement('img');
    img.src = thumb;
    img.alt = '';
    img.draggable = false;
    el.appendChild(img);
    $('inv').appendChild(el);
    this.slots.set(id, el);

    let start = null, dragging = false;
    const ghost = $('ghost');
    el.addEventListener('pointerdown', (e) => {
      start = { x: e.clientX, y: e.clientY };
      dragging = false;
      try { el.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    });
    el.addEventListener('pointermove', (e) => {
      if (!start) return;
      if (!dragging && !tool && Math.hypot(e.clientX - start.x, e.clientY - start.y) > 10) {
        dragging = true;
        el.classList.add('dragging');
        ghost.querySelector('img').src = img.src;
        ghost.style.display = 'block';
      }
      if (dragging) {
        ghost.style.left = e.clientX + 'px';
        ghost.style.top = e.clientY + 'px';
        this.game.dragHover(id, e.clientX, e.clientY);
      }
    });
    const end = (e) => {
      if (!start) return;
      const was = dragging;
      start = null;
      dragging = false;
      el.classList.remove('dragging');
      ghost.style.display = 'none';
      if (e.type === 'pointercancel') return;
      if (was) this.game.dropItem(id, e.clientX, e.clientY);
      else this.game.slotTapped(id);
    };
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
  },

  updateItem(id, name, thumb) {
    const el = this.slots.get(id);
    if (!el) return;
    el.title = name;
    el.setAttribute('aria-label', name);
    el.querySelector('img').src = thumb;
  },

  removeItem(id) {
    const el = this.slots.get(id);
    if (!el) return;
    this.slots.delete(id);
    el.classList.add('gone');
    setTimeout(() => el.remove(), 380);
  },

  setActive(id, on) {
    const el = this.slots.get(id);
    if (el) el.classList.toggle('active', on);
  },

  // ---------------------------------------------------------------- panels ---
  showNote() {
    $('note').classList.add('on');
  },
  hideNote() {
    $('note').classList.remove('on');
  },
  showInspect(name, desc) {
    const b = $('inspectBar');
    b.querySelector('.name').textContent = name;
    b.querySelector('.desc').textContent = desc;
    b.classList.add('on');
    $('hud').classList.remove('on');
  },
  setInspectText(name, desc) {
    const b = $('inspectBar');
    b.querySelector('.name').textContent = name;
    b.querySelector('.desc').textContent = desc;
  },
  hideInspect() {
    $('inspectBar').classList.remove('on');
    $('hud').classList.add('on');
  },
  showHint(text, more) {
    const b = $('hintBox');
    b.querySelector('span').textContent = text;
    b.querySelector('small').style.display = more ? 'block' : 'none';
    b.classList.add('on');
    $('hint').classList.remove('pulse');
    clearTimeout(this._hintTimer);
    this._hintTimer = setTimeout(() => this.hideHint(), 14000);
  },
  hideHint() {
    $('hintBox').classList.remove('on');
  },
  pulseHint(on) {
    $('hint').classList.toggle('pulse', on);
  },
  showEnd() {
    $('hud').classList.remove('on');
    $('end').classList.add('on');
  },
};

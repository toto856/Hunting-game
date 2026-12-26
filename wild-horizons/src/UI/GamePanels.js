// Panneaux de jeu : sac, rangements, boutique, atelier, ordinateur du chalet, sommeil, téléphone, carte, carnet, prélèvement.
import { ITEMS, CATEGORIES, SHELVES } from '../Data/items.js';
import { MISSIONS } from '../Data/missions.js';
import { FUEL_PRICES } from '../Data/buildings.js';
import { VEHICLES, PAINTS } from '../Data/vehicles.js';
import { CHAPTERS } from '../Data/story.js';
import { el, fmtMoney, fmtDist } from './Dom.js';

const hhmm = (h) => `${String(Math.floor(h)).padStart(2, '0')} h ${String(Math.floor((h % 1) * 60)).padStart(2, '0')}`;
const kg = (n) => `${n.toFixed(1).replace('.', ',')} kg`;

export class GamePanels {
  init(game) { this.game = game; this.tab = {}; }

  update() {
    const game = this.game, input = game.input, p = game.panels;
    if (game.state !== 'playing') return;
    const free = game.uiOpen === 0;
    const tog = (action, id, open) => { if (!input.pressed(action)) return; if (p.isOpen(id)) p.close(id); else if (free) open(); };
    tog('inventory', 'inventory', () => this.openInventory()); tog('map', 'map', () => this.openMap()); tog('phone', 'phone', () => this.openPhone()); tog('journal', 'journal', () => this.openJournal());
  }

  // ------------------------------------------------------------------ briques communes
  _open(id, title, sub, build, opts = {}) {
    const game = this.game;
    if (game.panels.isOpen(id)) game.panels.close(id);
    const body = el('div', { class: 'gp-body' }), subEl = el('div', { class: 'gp-sub', text: sub || '' });
    const node = el('div', { class: 'panel gp' + (opts.wide ? ' wide' : '') }, [el('div', { class: 'gp-head' }, [el('div', {}, [el('h3', { text: title }), subEl]), el('button', { class: 'btn gp-x', text: 'Fermer', onclick: () => game.panels.close(id) })]), body]);
    const refresh = () => { body.replaceChildren(...[].concat(build(refresh, subEl)).filter(Boolean)); };
    refresh();
    game.panels.open(id, node, { onClose: opts.onClose });
    return refresh;
  }
  _row(name, qty, desc, buttons = [], cls = '') {
    return el('div', { class: 'gp-row ' + cls }, [el('div', { class: 'gp-item' }, [el('b', { text: name }), qty ? el('span', { class: 'gp-qty', text: qty }) : null, desc ? el('small', { text: desc }) : null].filter(Boolean)), el('div', { class: 'gp-actions' }, buttons)]);
  }
  _btn(text, fn, primary, disabled) { const b = el('button', { class: 'btn' + (primary ? ' primary' : ''), text, onclick: fn }); if (disabled) b.disabled = true; return b; }
  _tabs(key, tabs, refresh) { return el('div', { class: 'gp-tabs' }, Object.entries(tabs).map(([k, label]) => el('button', { class: 'btn' + (this.tab[key] === k ? ' primary' : ''), text: label, onclick: () => { this.tab[key] = k; refresh(); } }))); }
  _wallet() { return `Compte : ${this.game.economy.label()}`; }

  // ------------------------------------------------------------------ sac et rangements
  openInventory() {
    const game = this.game, inv = game.inventory;
    this._open('inventory', 'Sac à dos', '', (refresh, sub) => {
      sub.textContent = `${kg(inv.weight())} sur ${inv.maxKg} kg · ${this._wallet()}`;
      const out = [], list = inv.list();
      for (const cat in CATEGORIES) {
        const items = list.filter((i) => i.def.cat === cat); if (!items.length) continue;
        out.push(el('div', { class: 'gp-cat', text: CATEGORIES[cat] }));
        for (const it of items) {
          const d = it.def, b = [];
          const act = d.eat ? (d.eat.thirst && !d.eat.hunger ? 'Boire' : 'Consommer') : d.wear ? (inv.worn[it.id] ? 'Retirer' : 'Enfiler') : d.equip ? (game.tools.hand === d.equip ? 'Ranger' : 'Prendre en main') : d.use || ['dog_treat', 'dog_food', 'binoculars', 'flashlight', 'phone', 'map_valley'].includes(it.id) ? 'Utiliser' : null;
          if (act) b.push(this._btn(act, () => { const closes = d.equip || d.use === 'call' || ['binoculars', 'phone', 'map_valley'].includes(it.id); if (closes) game.panels.close('inventory'); inv.use(it.id); if (!closes) refresh(); }, !!d.equip));
          out.push(this._row(d.label + (inv.worn[it.id] ? ' (porté)' : ''), it.n > 1 ? `× ${it.n}` : '', d.desc, b));
        }
      }
      if (!list.length) out.push(el('p', { class: 'gp-note', text: 'Le sac est vide.' }));
      out.push(el('p', { class: 'gp-note', text: `Raccourcis : [1] appareil photo · [2] carabine · [5] fusil · [3] mains libres · [4] appeau · [${game.input.label('binoculars', 'foot')}] jumelles · [${game.input.label('lamp', 'foot')}] lampe` }));
      return out;
    });
  }
  openStorage(id, label) {
    const game = this.game, inv = game.inventory, c = inv.container(id);
    this._open('storage', label || c.label, '', (refresh, sub) => {
      sub.textContent = `Sac : ${kg(inv.weight())} sur ${inv.maxKg} kg`;
      const col = (title, bag, from, to) => el('div', { class: 'gp-col' }, [el('div', { class: 'gp-cat', text: title }), ...(inv.list(bag).length ? inv.list(bag).map((it) => this._row(it.def.label, `× ${it.n}`, '', [this._btn(to === 'self' ? 'Prendre' : 'Déposer', () => { inv.move(from, to, it.id, 1); refresh(); }), it.n > 1 ? this._btn('Tout', () => { inv.move(from, to, it.id, it.n); refresh(); }) : null].filter(Boolean))) : [el('p', { class: 'gp-note', text: 'Vide.' })])]);
      return el('div', { class: 'gp-cols' }, [col('Sac à dos', inv.items, 'self', id), col(label || c.label, c.items, id, 'self')]);
    }, { wide: true });
  }

  // Armurerie du chalet : armes et munitions en un coup d'œil, à prendre ou à ranger.
  openArmoury() {
    const game = this.game, inv = game.inventory, id = 'storage_armoury', c = inv.container(id), tools = game.tools;
    const GUNS = [
      { id: 'rifle', ammo: 'ammo_308', key: 'slot2', use: 'Grand gibier : cerf, chevreuil, sanglier', specs: 'Calibre .308 · lunette 3-9× · 4 cartouches + 1 · réglée à 100 m' },
      { id: 'shotgun', ammo: 'ammo_12', key: 'slot5', use: 'Petit gibier et gibier d’eau : canard, lapin, renard', specs: 'Calibre 12 · deux coups · gerbe de plombs · portée utile 35 m' },
    ];
    const k = (a) => game.input.label(a, 'foot');
    this._open('armoury', 'Armurerie du chalet', '', (refresh, sub) => {
      sub.textContent = `Sac : ${kg(inv.weight())} sur ${inv.maxKg} kg`;
      const out = [];
      // Raccourci : tout le nécessaire pour une sortie.
      const ready = GUNS.filter((g) => (c.items[g.id] || 0) > 0);
      if (ready.length) out.push(el('div', { class: 'gp-row gp-kit' }, [el('div', { class: 'gp-item' }, [el('b', { text: 'S’équiper pour la chasse' }), el('small', { text: 'Prend les armes de la vitrine et une dotation de cartouches pour chacune.' })]),
        el('div', { class: 'gp-actions' }, [this._btn('Tout prendre', () => {
          for (const g of ready) { if (!inv.move(id, 'self', g.id, 1)) break; inv.move(id, 'self', g.ammo, Math.min(c.items[g.ammo] || 0, g.id === 'rifle' ? 12 : 15)); }
          game.events.emit('hud:toast', { title: 'Armurerie', time: 6, text: `Armes dans le sac — [${k('slot2')}] carabine · [${k('slot5')}] fusil · [${k('reload')}] charger. On ne tire pas près des habitations.` });
          refresh();
        }, true)])]));
      out.push(el('div', { class: 'gp-cat', text: 'Armes' }));
      for (const g of GUNS) {
        const d = ITEMS[g.id], here = (c.items[g.id] || 0) > 0, mine = inv.has(g.id), b = [];
        if (here) b.push(this._btn('Prendre', () => { if (inv.move(id, 'self', g.id, 1)) game.events.emit('hud:toast', { title: d.label, text: `Dans le sac — touche [${k(g.key)}] pour la prendre en main.`, time: 4.5 }); refresh(); }, true));
        if (mine) {
          b.push(this._btn(tools.hand === g.id ? 'En main' : 'Prendre en main', () => { game.panels.close('armoury'); tools.equip(g.id); }, !here, tools.hand === g.id));
          b.push(this._btn('Ranger', () => { if (tools.hand === g.id) tools.equip(null, true); inv.move('self', id, g.id, 1); refresh(); }));
        }
        const pr = game.progress, locked = pr && !pr.allows(d.rank);
        const state = here ? 'Dans la vitrine' : mine ? 'Sur vous' : locked ? `Verrouillée — le parc vous la confie au rang ${d.rank} (vous êtes au rang ${pr.level})` : `Pas encore acquise — ${d.price.toLocaleString('fr-FR')} crédits au rayon équipement de la station`;
        out.push(this._row(d.label, state, `${g.use}. ${g.specs}.`, b, here || mine ? '' : 'dim'));
        const a = ITEMS[g.ammo], inCab = c.items[g.ammo] || 0, onMe = inv.count(g.ammo), ab = [];
        if (inCab > 0) { ab.push(this._btn(`Prendre ${Math.min(10, inCab)}`, () => { inv.move(id, 'self', g.ammo, Math.min(10, inCab)); refresh(); })); if (inCab > 10) ab.push(this._btn('Tout', () => { inv.move(id, 'self', g.ammo, inCab); refresh(); })); }
        if (onMe > 0) ab.push(this._btn('Déposer', () => { inv.move('self', id, g.ammo, onMe); refresh(); }));
        out.push(this._row(a.label.replace(' (à l’unité)', ''), `vitrine × ${inCab} · sac × ${onMe}`, inCab + onMe === 0 ? `Épuisées : ${a.pack} cartouches pour ${a.price * a.pack} crédits à la station.` : '', ab, 'sub'));
      }
      // Reste du matériel de chasse rangé ici ou déposable.
      const extra = inv.list(c.items).filter((it) => !GUNS.some((g) => g.id === it.id || g.ammo === it.id));
      const mineX = inv.list().filter((it) => ['weapon', 'tool', 'paper'].includes(it.def.cat) && !['phone'].includes(it.id) && !GUNS.some((g) => g.id === it.id || g.ammo === it.id));
      if (extra.length || mineX.length) out.push(el('div', { class: 'gp-cat', text: 'Autre matériel' }));
      for (const it of extra) out.push(this._row(it.def.label, `vitrine × ${it.n}`, '', [this._btn('Prendre', () => { inv.move(id, 'self', it.id, 1); refresh(); })]));
      for (const it of mineX) out.push(this._row(it.def.label, `sac × ${it.n}`, '', [this._btn('Déposer', () => { if (tools.hand === it.def.equip) tools.equip(null, true); inv.move('self', id, it.id, 1); refresh(); })]));
      out.push(el('p', { class: 'gp-note', text: `Une fois dehors : [${k('slot2')}] carabine, [${k('slot5')}] fusil, [${k('aim')}] épauler, [${k('fire')}] tirer, [${k('reload')}] recharger. Les bracelets de prélèvement s’achètent à la caisse de la station.` }));
      return out;
    }, { wide: true });
  }

  // ------------------------------------------------------------------ boutique et atelier
  openShop(shelf) {
    const game = this.game, inv = game.inventory, eco = game.economy;
    this.tab.shop = shelf in SHELVES ? shelf : 'food';
    this._open('shop', 'Pine Creek Junction — boutique', '', (refresh, sub) => {
      const disc = game.progress ? game.progress.discount() : 0;
      sub.textContent = this._wallet() + (disc ? ` · remise de rang ${Math.round(disc * 100)} %` : '');
      const out = [this._tabs('shop', SHELVES, refresh)], cur = this.tab.shop;
      for (const id in ITEMS) {
        const d = ITEMS[id]; if (d.shelf !== cur) continue;
        const pr = game.progress, locked = !!(pr && !pr.allows(d.rank)), n = d.pack || 1, price = pr ? pr.price(d.price * n) : d.price * n;
        out.push(this._row(d.label + (n > 1 ? ` (lot de ${n})` : ''), locked ? `Rang ${d.rank} requis` : fmtMoney(price), locked ? `${d.desc} Réservé au rang ${d.rank} : gagnez de l’expérience avec les missions, les photos et les prélèvements conformes.` : d.desc, [this._btn('Acheter', () => {
          if (locked) return;
          const heavy = inv.weight() + d.kg * n > inv.maxKg, near = heavy && game.vehicles ? game.vehicles.nearest(game.player.pos, 70) : null, v = near && game.vehicles.usable(near) ? near : game.vehicles && heavy ? game.vehicles.list.find((o) => game.vehicles.usable(o) && o.pos.distanceTo(game.player.pos) < 70) || null : null;
          if (heavy && !v) { game.events.emit('hud:toast', { title: 'Sac', text: 'Trop lourd pour votre sac. Garez votre véhicule devant la boutique pour le charger.', kind: 'warn' }); return; }
          if (!eco.spend(price, d.label)) return;
          if (heavy) { const c = inv.container(v.id).items; c[id] = (c[id] || 0) + n; game.events.emit('hud:toast', { title: 'Achat', text: `${d.label} chargé ${v.def.cargo.where} du ${v.def.short}.` }); } else inv.add(id, n);
          game.events.emit('shop:buy', { id, price }); refresh();
        }, false, locked || !eco.canAfford(price))], locked ? 'dim' : inv.count(id) ? 'owned' : ''));
      }
      if (cur === 'counter') {
        out.push(el('div', { class: 'gp-cat', text: 'Vendre' }));
        const bags = [['self', inv.items]]; let any = false;
        for (const o of game.vehicles ? game.vehicles.list : []) if (game.vehicles.usable(o) && o.pos.distanceTo(game.player.pos) < 70) bags.push([o.id, inv.container(o.id).items]);
        for (const [from, bag] of bags) for (const it of inv.list(bag)) {
          if (!it.def.sell) continue; any = true;
          out.push(this._row(`${it.def.label}${from !== 'self' ? ` (${VEHICLES[from].short})` : ''}`, `× ${it.n} — ${fmtMoney(it.def.sell * it.n)}`, '', [this._btn('Vendre', () => { const total = it.def.sell * it.n; if (from === 'self') inv.remove(it.id, it.n); else delete bag[it.id]; eco.earn(total, `Vente — ${it.def.label}`); game.events.emit('shop:sell', { id: it.id, total }); refresh(); }, true)]));
        }
        if (!any) out.push(el('p', { class: 'gp-note', text: 'Rien à vendre pour l’instant. La station rachète venaison, peaux et trophées.' }));
        out.push(el('p', { class: 'gp-note', text: `Carburant : essence ${FUEL_PRICES.petrol.toFixed(2).replace('.', ',')} cr / L — servez-vous aux pompes, le total est débité à la fin du plein.` }));
      }
      return out;
    }, { wide: true });
  }
  openGarage(pos) {
    const game = this.game, eco = game.economy;
    this._open('garage', 'Atelier de Pine Creek', '', (refresh, sub) => {
      sub.textContent = this._wallet();
      const all = game.vehicles ? game.vehicles.list.filter((o) => game.vehicles.usable(o) && o.pos.distanceTo(pos || game.player.pos) < 45) : [];
      const v = all.sort((a, b) => a.pos.distanceTo(pos || game.player.pos) - b.pos.distanceTo(pos || game.player.pos))[0];
      if (!v) return el('p', { class: 'gp-note', text: 'Aucun de vos véhicules devant l’atelier. Amenez-le dans une des baies ou sur le parking.' });
      const repair = Math.round(40 + v.damage * 1400), pct = (x) => `${Math.round(x * 100)} %`;
      return [
        this._row(v.def.label, '', `Plaque ${v.def.plate} · ${Math.round(v.odo).toLocaleString('fr-FR')} km au compteur`),
        this._row('Moteur et carrosserie', v.damage < 0.02 ? 'En bon état' : `Usure ${pct(v.damage)}`, 'Remise en état complète : moteur, direction, tôlerie.', [this._btn(`Réparer — ${fmtMoney(repair)}`, () => { if (eco.spend(repair, 'Atelier — réparation')) { v.repair(); game.events.emit('garage:repair', { vehicle: v }); refresh(); } }, true, v.damage < 0.02)]),
        this._row('Lavage', `Salissure ${pct(v.dirt)}`, 'Haute pression et séchage.', [this._btn(`Laver — ${fmtMoney(15)}`, () => { if (eco.spend(15, 'Atelier — lavage')) { v.wash(); refresh(); } }, false, v.dirt < 0.03)]),
        this._row('Carburant', `${v.fuel.toFixed(1).replace('.', ',')} L sur ${v.fuelMax} L`, 'Le plein se fait aux pompes, devant la boutique.'),
        el('div', { class: 'gp-cat', text: 'Peinture' }),
        this._row('Teinte de carrosserie', (PAINTS.find((c) => c.hex === v.paint) || { label: 'Teinte d’origine' }).label, `Nouvelle teinte, vernis compris : ${fmtMoney(350)}.`,
          [el('div', { class: 'gp-swatches' }, PAINTS.map((c) => el('button', { type: 'button', class: 'gp-swatch' + (c.hex === v.paint ? ' on' : ''), title: c.label, 'aria-label': c.label, style: `background:${c.hex}`,
            onclick: () => { if (c.hex !== v.paint && eco.spend(350, `Atelier — peinture ${c.label.toLowerCase()}`)) { v.setPaint(c.hex); refresh(); } } })))]),
      ];
    });
  }

  // ------------------------------------------------------------------ chalet
  openSleep() {
    const game = this.game, env = game.env;
    this._open('sleep', 'Dormir', `Il est ${hhmm(env.time)}. La partie est sauvegardée au réveil.`, () => {
      const opt = (label, until) => this._btn(label, () => { game.panels.close('sleep'); const h = game.needs.sleep(until); game.events.emit('hud:toast', { title: 'Réveil', text: `Vous avez dormi ${Math.round(h)} h. Il est ${hhmm(game.env.time)}, ${Math.round(game.env.temperature)} °C.`, time: 6 }); });
      return el('div', { class: 'gp-list' }, [opt('Jusqu’à l’aube — 05 h 45', 5.75), opt('Jusqu’au matin — 08 h 00', 8), opt('Jusqu’à l’après-midi — 14 h 00', 14), opt('Jusqu’au crépuscule — 18 h 30', 18.5), opt('Une heure de sieste', (env.time + 1) % 24)]);
    });
  }
  openComputer() {
    const game = this.game, tools = game.tools, eco = game.economy, ms = game.missions;
    this.tab.pc = this.tab.pc || 'photos';
    this._open('computer', 'Portail du parc de Black Pine Valley', '', (refresh, sub) => {
      sub.textContent = this._wallet();
      const out = [this._tabs('pc', { photos: 'Recensement photo', missions: 'Missions', account: 'Compte', weather: 'Météo' }, refresh)], cur = this.tab.pc;
      if (cur === 'photos') {
        const unsold = tools.photos.filter((p) => !p.sold && p.value > 0), total = unsold.reduce((s, p) => s + p.value, 0);
        out.push(el('p', { class: 'gp-note', text: 'Le parc rémunère les clichés nets du recensement : plus le sujet remplit le cadre et reste calme, mieux il est noté.' }));
        out.push(this._btn(unsold.length ? `Envoyer ${unsold.length} cliché${unsold.length > 1 ? 's' : ''} — ${fmtMoney(total)}` : 'Aucun nouveau cliché à envoyer', () => { tools.sellPhotos(); refresh(); }, true, !unsold.length));
        out.push(el('div', { class: 'gp-grid' }, tools.photos.map((p) => el('div', { class: 'gp-photo' + (p.sold ? ' sold' : '') }, [p.thumb ? el('img', { src: p.thumb, alt: p.label }) : el('div', { class: 'gp-nothumb', text: 'Aperçu indisponible' }), el('span', { text: `${p.label}${p.score ? ' · ' + p.score + ' / 100' : ''}${p.distance ? ' · ' + p.distance + ' m' : ''}${p.sold ? ' · envoyé' : ''}` })]))));
        if (!tools.photos.length) out.push(el('p', { class: 'gp-note', text: 'Aucune photographie pour le moment.' }));
      } else if (cur === 'missions') out.push(...this._missionNodes(ms));
      else if (cur === 'account') {
        out.push(this._row('Solde', eco.label(), `Dépensé : ${fmtMoney(eco.spent)} · Gagné : ${fmtMoney(eco.earned)}`));
        for (const l of eco.ledger) out.push(this._row(l.label, `${l.delta > 0 ? '+' : ''}${fmtMoney(l.delta)}`, '', [], l.delta < 0 ? 'neg' : 'pos'));
        if (!eco.ledger.length) out.push(el('p', { class: 'gp-note', text: 'Aucun mouvement.' }));
      } else out.push(...this._weatherNodes());
      return out;
    }, { wide: true });
  }
  _missionNodes(ms) {
    const m = ms.mission, out = [];
    if (m) { out.push(el('div', { class: 'gp-cat', text: `En cours — ${m.title}` }), el('p', { class: 'gp-note', text: `${m.giver} : « ${m.brief} »` })); for (const o of ms.objectives()) out.push(el('div', { class: 'obj-line' + (o.done ? ' done' : ''), text: (o.done ? '✓ ' : '· ') + o.text + (o.optional ? ' (facultatif)' : '') })); out.push(el('p', { class: 'gp-note', text: `Récompense : ${fmtMoney(m.reward)}` })); }
    else out.push(el('p', { class: 'gp-note', text: 'Aucune mission en cours.' }));
    if (ms.done.length) { out.push(el('div', { class: 'gp-cat', text: 'Terminées' })); for (const id of ms.done) out.push(el('div', { class: 'obj-line done', text: '✓ ' + MISSIONS[id].title })); }
    return out;
  }
  _weatherNodes() {
    const game = this.game, env = game.env, w = game.weather, out = [];
    out.push(this._row('Maintenant', `${Math.round(env.temperature)} °C`, `${w && w.label ? w.label : ''} · vent ${Math.round((env.wind.strength || 0) * 40)} km/h`));
    for (const f of (w && w.forecast ? w.forecast() : []).slice(0, 5)) out.push(this._row(f.inHours < 1 ? 'Dans l’heure' : `Dans ${Math.round(f.inHours)} h`, `${Math.round(f.temp)} °C`, f.label));
    return out;
  }
  openNotices() {
    const game = this.game;
    this._open('notices', 'Tableau d’affichage', 'Pine Creek Junction', () => [
      ...this._missionNodes(game.missions),
      el('div', { class: 'gp-cat', text: 'Règlement du parc' }),
      el('p', { class: 'gp-note', text: 'Bracelet obligatoire pour tout prélèvement. Tir interdit à moins de 150 m des bâtiments et depuis un véhicule. Identifiez votre cible et ce qu’il y a derrière. Chiens tenus au pied hors action de chasse.' }),
      el('div', { class: 'gp-cat', text: 'Prévisions' }), ...this._weatherNodes(),
    ]);
  }

  // ------------------------------------------------------------------ téléphone, carte, carnet
  openPhone() {
    const game = this.game, ms = game.missions;
    this.tab.phone = this.tab.phone || 'messages';
    this._open('phone', 'Téléphone', `${game.env.dateLabel} · ${hhmm(game.env.time)}`, (refresh) => {
      const out = [this._tabs('phone', { messages: `Messages${ms.unread ? ' (' + ms.unread + ')' : ''}`, missions: 'Missions', weather: 'Météo', dog: 'Chien' }, refresh)], cur = this.tab.phone;
      if (cur === 'messages') {
        for (const m of ms.messages) { out.push(this._row(m.from, `${m.day} · ${hhmm(m.time)}`, m.text, [], m.read ? '' : 'unread')); m.read = true; }
        ms.unread = 0; if (!ms.messages.length) out.push(el('p', { class: 'gp-note', text: 'Aucun message.' }));
      } else if (cur === 'missions') out.push(...this._missionNodes(ms));
      else if (cur === 'weather') out.push(...this._weatherNodes());
      else { const d = game.dog; out.push(d && d.loaded ? this._row(`${d.name} — ${d.breed}`, `Affection ${Math.round(d.affection)} / 100`, `Faim ${Math.round(d.hunger * 100)} % · Énergie ${Math.round(d.energy * 100)} % · à ${fmtDist(d.pos.distanceTo(game.player.pos))}`, [this._btn('Ordres', () => { game.panels.close('phone'); d.openMenu(); })]) : el('p', { class: 'gp-note', text: 'Pas de chien.' })); }
      out.push(el('div', { class: 'gp-actions end' }, [this._btn('Carte', () => { game.panels.close('phone'); this.openMap(); }), this._btn('Carnet', () => { game.panels.close('phone'); this.openJournal(); }), this._btn('Sauvegarder', () => { game.events.emit('save:request', game.menus ? game.menus.slot : 'auto'); })]));
      return out;
    });
  }
  _mapBase() {
    if (this._map) return this._map;
    const w = this.game.world, N = 384, c = document.createElement('canvas'); c.width = c.height = N;
    const ctx = c.getContext('2d'), img = ctx.createImageData(N, N), d = img.data, step = w.size / N;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const x = -w.half + (i + 0.5) * step, z = -w.half + (j + 0.5) * step, h = w.heightAt(x, z), wat = w.waterAt(x, z) > h + 0.05;
      let r, g, b;
      if (wat) { r = 62; g = 96; b = 118; }
      else {
        const sh = clamp01(0.62 + (w.heightAt(x - step, z - step) - w.heightAt(x + step, z + step)) * 0.035), f = w.forestAt(x, z), hi = clamp01((h - 120) / 260);
        r = (150 - 70 * f + 70 * hi) * sh; g = (158 - 40 * f + 55 * hi) * sh; b = (112 - 52 * f + 80 * hi) * sh;
        const rd = w.roadAt(x, z); if (rd && rd.dist < 1.5) { const a = rd.road.type === 'asphalt'; r = a ? 58 : 176; g = a ? 58 : 150; b = a ? 60 : 110; }
      }
      const k = (j * N + i) * 4; d[k] = r; d[k + 1] = g; d[k + 2] = b; d[k + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    return (this._map = c);
  }
  openMap() {
    const game = this.game, w = game.world, p = game.player, S = 640;
    const cv = el('canvas', { class: 'gp-map', width: S, height: S }), ctx = cv.getContext('2d');
    const X = (x) => (x + w.half) / w.size * S, Y = (z) => (z + w.half) / w.size * S;
    ctx.imageSmoothingEnabled = true; ctx.drawImage(this._mapBase(), 0, 0, S, S);
    ctx.font = '600 12px Inter, Arial, sans-serif'; ctx.textAlign = 'center';
    const dot = (x, z, color, label, r = 5) => { ctx.fillStyle = color; ctx.strokeStyle = 'rgba(0,0,0,0.7)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(X(x), Y(z), r, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); if (label) { ctx.lineWidth = 3; ctx.strokeText(label, X(x), Y(z) - r - 5); ctx.fillStyle = '#f0ece2'; ctx.fillText(label, X(x), Y(z) - r - 5); } };
    for (const k in w.places) { const pl = w.places[k]; dot(pl.x, pl.z, '#ece8df', pl.name, 3); }
    for (const v of game.vehicles ? game.vehicles.list : []) if (game.vehicles.usable(v)) dot(v.pos.x, v.pos.z, '#d9822b', v.def.short.charAt(0).toUpperCase() + v.def.short.slice(1), 5);
    if (game.dog && game.dog.loaded && !game.dog.inVehicle) dot(game.dog.pos.x, game.dog.pos.z, '#c9a26a', game.dog.name, 4);
    const m = game.missions.mission; if (m) for (const o of m.objectives) if (o.type === 'visit' && w.places[o.place]) dot(w.places[o.place].x, w.places[o.place].z, '#e8c23a', 'Objectif', 7);
    const herd = game.missions.flags.herd; if (herd && game.missions.active === 'first_light') dot(herd[0], herd[1], '#e8c23a', 'Harde signalée', 6);
    // Joueur : flèche orientée.
    ctx.save(); ctx.translate(X(p.pos.x), Y(p.pos.z)); ctx.rotate(-p.yaw); ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#000'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, -11); ctx.lineTo(7, 8); ctx.lineTo(0, 4); ctx.lineTo(-7, 8); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore();
    ctx.fillStyle = '#f0ece2'; ctx.textAlign = 'left'; ctx.fillText('N ↑    1 carreau = 500 m', 12, S - 12);
    ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.lineWidth = 1; for (let g = 500; g < w.size; g += 500) { ctx.beginPath(); ctx.moveTo(g / w.size * S, 0); ctx.lineTo(g / w.size * S, S); ctx.moveTo(0, g / w.size * S); ctx.lineTo(S, g / w.size * S); ctx.stroke(); }
    this._open('map', 'Black Pine Valley', 'Zone ouverte : 2 km × 2 km · le nord est en haut', () => cv, { wide: true });
  }
  openJournal() {
    const game = this.game, t = game.tools, sp = game.wildlife ? game.wildlife.species : {};
    this._open('journal', 'Carnet de terrain', `${game.env.dateLabel}`, () => {
      const out = [], pr = game.progress;
      if (pr && !pr.free) {
        const nx = pr.next(), ch = pr.chapter();
        out.push(el('div', { class: 'gp-cat', text: 'Progression' }),
          this._row(`Rang ${pr.level} — ${pr.title}`, nx ? `${pr.xp} / ${nx.xp} XP` : `${pr.xp} XP`, nx ? `Au rang suivant (${nx.title}) : ${nx.gives.join(' · ')}.` : 'Rang maximal atteint.'),
          el('div', { class: 'gp-xp' }, [el('i', { style: `width:${Math.round(pr.ratio() * 100)}%` })]));
        CHAPTERS.forEach((c, i) => {
          const done = c.missions.filter((m) => game.missions.done.includes(m)).length, cur = ch && ch.index === i;
          out.push(this._row(c.title, `${done} / ${c.missions.length}`, c.missions.map((m) => `${game.missions.done.includes(m) ? '✓' : game.missions.active === m ? '▸' : '·'} ${MISSIONS[m].title}`).join('   '), [], done === c.missions.length ? 'owned' : cur ? '' : 'dim'));
        });
      } else if (pr) out.push(el('div', { class: 'gp-cat', text: 'Monde libre' }), this._row('Tout est ouvert', 'Crédits illimités', 'Aucune mission imposée : photographiez, explorez, régulez. Les trois véhicules sont à vous.'));
      out.push(el('div', { class: 'gp-cat', text: 'Espèces' }));
      for (const id in sp) { const s = t.species[id]; out.push(this._row(sp[id].label, s ? `${s.photos} photo${s.photos > 1 ? 's' : ''} · meilleure note ${s.best}${s.harvest ? ' · ' + s.harvest + ' prélèvement' + (s.harvest > 1 ? 's' : '') : ''}` : 'Pas encore observée', sp[id].note || '', [], s ? '' : 'dim')); }
      const v = game.vehicles && game.vehicles.main();
      out.push(el('div', { class: 'gp-cat', text: 'Bilan' }), this._row('Photographies', String(t.stats.photos), `Meilleure note : ${t.stats.bestPhoto} / 100`), this._row('Tirs', `${t.stats.hits} atteinte${t.stats.hits > 1 ? 's' : ''} sur ${t.stats.shots}`, `Prélèvements : ${t.stats.harvest}`),
        this._row('Missions terminées', String(game.missions.done.length), ''), v ? this._row(v.def.label, `${Math.round(v.odo).toLocaleString('fr-FR')} km`, `Carburant ${v.fuel.toFixed(0)} L · salissure ${Math.round(v.dirt * 100)} %`) : null);
      return out;
    });
  }

  // Véhicule à vendre sur le parking de la station (mode Histoire).
  openDealer(v) {
    const game = this.game, eco = game.economy, pr = game.progress, d = v.def;
    this._open('dealer', d.label, 'Pine Creek Junction — véhicules', (refresh, sub) => {
      sub.textContent = this._wallet();
      const price = pr ? pr.price(d.price) : d.price, locked = pr && !pr.allows(d.rank), mine = !pr || pr.owns(v.id);
      return [
        el('img', { class: 'gp-shot', src: `assets/ui/vehicles/${d.id}.webp`, alt: '' }),
        this._row(d.label, mine ? 'À vous' : fmtMoney(price), d.desc),
        this._row('Fiche', `${d.seats} places · ${d.cargoKg} kg`, `Réservoir ${d.fuelMax} L · ${d.mass.toLocaleString('fr-FR')} kg · couple ${d.engine.torque} N·m · transmission intégrale enclenchable`),
        this._row('Condition', `Rang ${d.rank}`, locked ? `Réservé au rang ${d.rank} : vous êtes au rang ${pr.level}. Les missions, les photos et les prélèvements conformes font monter le rang.` : 'Votre rang suffit.', [], locked ? 'neg' : ''),
        el('div', { class: 'gp-actions end' }, [mine ? this._btn('Monter', () => { game.panels.close('dealer'); game.vehicles.enter(v); }, true)
          : this._btn(`Acheter — ${fmtMoney(price)}`, () => { if (locked || !eco.spend(price, `Achat — ${d.label}`)) return; pr.own(v.id); v.fuel = Math.max(v.fuel, d.fuelMax * 0.5); game.events.emit('hud:toast', { title: d.label, text: 'Les clés sont à vous. Il vous attend sur le parking de la station.', time: 7 }); game.events.emit('save:request', 'auto'); refresh(); }, true, locked || !eco.canAfford(price)),
          this._btn('Fermer', () => game.panels.close('dealer'))]),
      ];
    });
  }

  // ------------------------------------------------------------------ prélèvement
  openHarvest(a) {
    const game = this.game, t = game.tools, info = t.harvestInfo(a), shot = a.shot;
    this._open('harvest', a.label, a.def.label, () => [
      this._row('Animal', `${a.sex === 'm' ? 'Mâle' : 'Femelle'} · environ ${a.age} an${a.age > 1 ? 's' : ''}`, info.protected ? 'Espèce protégée : aucun prélèvement autorisé.' : `Venaison estimée : ${info.kg} kg${info.antlers ? ' · bois' : ''}${info.hide ? ' · peau' : ''}`),
      shot ? this._row('Tir', `${shot.distance} m`, shot.clean ? 'Atteinte nette : l’animal n’a pas souffert.' : 'Atteinte imparfaite : visez la zone vitale, derrière l’épaule.') : null,
      info.protected
        ? this._row('Réglementation', 'Tir interdit', 'Le signaler à la garde entraîne une amende de 800 crédits. Aucun bracelet n’existe pour cette espèce.', [], 'neg')
        : this._row('Bracelet', info.hasPermit ? 'En votre possession' : 'Absent', info.hasPermit ? 'Il sera apposé sur l’animal.' : 'Sans bracelet, le prélèvement est une infraction : amende de 400 crédits.', [], info.hasPermit ? '' : 'neg'),
      el('div', { class: 'gp-actions end' }, [this._btn(info.protected ? 'Signaler à la garde' : 'Prélever', () => { game.panels.close('harvest'); t.harvest(a); }, true), this._btn('Laisser sur place', () => game.panels.close('harvest'))]),
    ]);
  }
}
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

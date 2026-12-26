// Saisons : traduit la date en apparence du monde (feuillage, herbe, sol).
export class Seasons {
  async init(game) { this._key = ''; this.apply(game); game.events.on('env:newday', () => this.apply(game)); }
  apply(game) {
    const env = game.env, autumn = env.autumn, winter = env.winter, s = env.season, t = env.seasonT;
    const lateSummer = s === 1 ? t : 0, spring = s === 0 ? 1 - t : 0;
    const leaves = Math.min(1, 0.18 + autumn * 0.78 + winter * 0.45);
    const yellow = Math.min(1, lateSummer * 0.3 + autumn * 0.55 + winter * 0.8 + spring * 0.2);
    if (game.terrain) game.terrain.setSeason(leaves, yellow);
    if (game.forest) game.forest.setSeason(autumn, winter);
    if (game.grass) game.grass.setSeason(yellow, env.snowCover, 1 - winter * 0.45 - spring * 0.15);
    this._key = `${env.day}`;
  }
  update() { if (this._key !== `${this.game.env.day}`) this.apply(this.game); }
}

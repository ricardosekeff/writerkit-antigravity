import EasyStar from 'easystarjs';

/**
 * Gerenciador de pathfinding A* (4 direções) usando EasyStar.js.
 */
export class PathManager {
  constructor(walkableGrid) {
    this.grid = walkableGrid;
    this.rows = walkableGrid.length;
    this.cols = walkableGrid[0]?.length || 0;
    this.easystar = new EasyStar.js();
    this.easystar.setGrid(walkableGrid);
    this.easystar.setAcceptableTiles([0]);
    this.easystar.disableDiagonals();
    this.easystar.enableSync();
  }

  /**
   * Calcula caminho tile-a-tile entre fromTile e toTile.
   * Retorna Promise<Array<{x: number, y: number}>> (excluindo o tile inicial).
   */
  findPath(fromTile, toTile) {
    return new Promise((resolve) => {
      const fx = Math.max(0, Math.min(this.cols - 1, Math.round(fromTile.x)));
      const fy = Math.max(0, Math.min(this.rows - 1, Math.round(fromTile.y)));
      const tx = Math.max(0, Math.min(this.cols - 1, Math.round(toTile.x)));
      const ty = Math.max(0, Math.min(this.rows - 1, Math.round(toTile.y)));

      if (fx === tx && fy === ty) {
        resolve([]);
        return;
      }

      this.easystar.findPath(fx, fy, tx, ty, (path) => {
        if (!path || path.length === 0) {
          resolve([]);
          return;
        }
        // Remove o ponto inicial pois o agente já está nele
        resolve(path.slice(1));
      });
      this.easystar.calculate();
    });
  }
}

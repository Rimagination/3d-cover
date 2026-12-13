// Sculta GLB, Y up. Keep the perforated face visible on first load.
export const caption = 'Sculta 参数化建模示例。切换图层查看底框、孔板和孔口环。尺寸与材质为示意。';
export const framing = {
  directions: [[.35, .98, .68], [-.63, .36, .55], [.16, .6, .8]],
  width: .0133,
  detail: [.00115, .001, .00115],
  detailZoom: 3.25,
};
export const layer = mesh => ({frame: '底框', plate: '孔板', rims: '孔口环'})[mesh.name];

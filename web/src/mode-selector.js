import './mode-selector.css';

export function modeSelector(active) {
  return `<div class="mode-picker" role="group" aria-label="Modo de interface">
    <button type="button" data-interface-mode="simples" aria-pressed="${active === 'simples'}">Simplificado</button>
    <button type="button" data-interface-mode="tecnico" aria-pressed="${active === 'tecnico'}">Técnico</button>
  </div>`;
}

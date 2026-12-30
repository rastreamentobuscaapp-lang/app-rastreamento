// Tema do Comando (escuro ou claro). Roda no <head>, antes da pintura, para a
// tela não piscar. O padrão é o claro (carta de dia); a escolha fica no aparelho (Ferramentas → Configurações).
(function () {
  var valor = 'claro';
  try { if (localStorage.getItem('gbs-painel-tema') === 'escuro') valor = 'escuro'; } catch (e) { /* sem armazenamento: claro */ }
  document.documentElement.setAttribute('data-tema', valor);
})();

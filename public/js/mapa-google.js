/* =====================================================================
 * mapa-google.js — fundo do Google (ruas com nomes de estabelecimentos, e satélite com nomes) pela Map Tiles API oficial.
 *
 *   - Só liga com a chave em APP_CONFIG.googleMapsChave (/api/config, variável GOOGLE_MAPS_API_KEY). Sem ela, nada muda.
 *     A chave aparece no navegador (é assim com todo mapa do Google): a proteção é a restrição por site no Google Cloud.
 *   - Cada tipo de mapa usa uma "sessão" (createSession, vale cerca de 2 semanas), guardada no aparelho para não pedir de novo.
 *   - Quando o Google não responde (sem internet, cota, chave recusada), a camada mostra sozinha o fundo RESERVA (opção
 *     `reserva`, função que recebe 'rede' ou 'recusa' e devolve uma camada do Leaflet) e volta ao Google quando ele responder.
 *   - Regras do Google: os quadros NÃO podem ser guardados para uso sem internet nem ir para os relatórios (o sw.js não os
 *     guarda), e o crédito ("Google Maps" + direitos da área, do pedido viewport) tem de ficar visível no mapa.
 *   API: window.MapaGoogle = { disponivel(), camada(tipo, opcoes) }; a camada tem mostrandoGoogle() e o evento 'fundotrocado'.
 * ===================================================================== */
(function (global) {
  'use strict';

  var API = 'https://tile.googleapis.com/';
  var CHAVE_SESSOES = 'gbs-google-sessoes';
  var VAZIO = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';
  var REFERENCIA = 'strict-origin-when-cross-origin';   // a restrição da chave por site precisa do endereço (só a origem é enviada)
  var FALHAS_SEGUIDAS = 4;
  var ESPERA_REDE_MS = 20000, ESPERA_RECUSA_MS = 600000;
  var TIPOS = {
    ruas: { corpo: { mapType: 'roadmap' }, zoom: 19 },
    // satélite com ruas e nomes (o "híbrido" do Google). O zoom com foto varia por lugar: começa em 18 e sobe onde houver
    satelite: { corpo: { mapType: 'satellite', layerTypes: ['layerRoadmap'], overlay: false }, zoom: 18 },
  };

  /* ---------- Contas sem tela (testadas em testes/mapa_google.test.js) ---------- */
  function corpoSessao(tipo, altaDefinicao) {
    var c = Object.assign({ language: 'pt-BR', region: 'BR' }, TIPOS[tipo].corpo);
    if (altaDefinicao) { c.scale = 'scaleFactor2x'; c.highDpi = true; }
    return c;
  }
  // Sessão guardada ainda serve? (mesma chave e pelo menos 1 hora de validade)
  function sessaoValida(s, chave, agora) {
    return Boolean(s && s.sessao && s.chave === chave && Number(s.expira) * 1000 > agora + 3600000);
  }
  // Maior zoom com imagem no ponto, pelos retângulos do pedido viewport (null = não informado).
  function zoomNoPonto(retangulos, lat, lng) {
    var z = null;
    (retangulos || []).forEach(function (r) {
      var naLng = r.west <= r.east ? lng >= r.west && lng <= r.east : lng >= r.west || lng <= r.east;
      if (lat >= r.south && lat <= r.north && naLng && r.maxZoom > 0) z = Math.max(z || 0, r.maxZoom);
    });
    return z;
  }
  function escapar(t) {
    return String(t || '').replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  }
  function credito(direitos) {
    return '<span class="credito-google" translate="no">Google Maps</span>' + (direitos ? ' · ' + escapar(direitos) : '');
  }

  /* ---------- Sessões ---------- */
  function chaveGoogle() { return (global.APP_CONFIG && global.APP_CONFIG.googleMapsChave) || ''; }
  function disponivel() { return Boolean(chaveGoogle() && global.L && global.fetch); }

  function lerSessoes() { try { return JSON.parse(global.localStorage.getItem(CHAVE_SESSOES) || '{}') || {}; } catch (e) { return {}; } }
  function gravarSessao(id, s) {
    try {
      var t = lerSessoes();
      if (s) t[id] = s; else delete t[id];
      global.localStorage.setItem(CHAVE_SESSOES, JSON.stringify(t));
    } catch (e) { /* sem armazenamento: pede de novo na próxima vez */ }
  }

  // Erro com .motivo: 'rede' (não chegou ao Google) ou 'recusa' (chave, cota ou faturamento).
  function pedir(caminho, opcoes) {
    var limite = new Promise(function (_, rejeitar) { setTimeout(function () { rejeitar(new Error('o Google demorou a responder')); }, 12000); });
    var pedido = global.fetch(API + caminho, Object.assign({ referrerPolicy: REFERENCIA, credentials: 'omit' }, opcoes || {}));
    return Promise.race([pedido, limite]).catch(function (e) { e.motivo = 'rede'; throw e; }).then(function (r) {
      if (r.ok) return r.json();
      return r.json().catch(function () { return {}; }).then(function (j) {
        var e = new Error((j.error && j.error.message) || 'erro ' + r.status);
        e.status = r.status;
        e.motivo = r.status >= 500 ? 'rede' : 'recusa';
        throw e;
      });
    });
  }

  var pedindo = {};   // uma sessão por tipo de cada vez, mesmo com dois mapas abrindo juntos
  function obterSessao(tipo) {
    var chave = chaveGoogle(), alta = (global.devicePixelRatio || 1) > 1, id = tipo + (alta ? '2x' : '');
    var guardada = lerSessoes()[id];
    if (sessaoValida(guardada, chave, Date.now())) return Promise.resolve(guardada.sessao);
    if (!pedindo[id]) {
      pedindo[id] = pedir('v1/createSession?key=' + encodeURIComponent(chave), {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpoSessao(tipo, alta)),
      }).then(function (r) {
        gravarSessao(id, { sessao: r.session, expira: r.expiry, chave: chave });
        return r.session;
      });
      var soltar = function () { delete pedindo[id]; };
      pedindo[id].then(soltar, soltar);
    }
    return pedindo[id];
  }
  function esquecerSessao(tipo) { gravarSessao(tipo, null); gravarSessao(tipo + '2x', null); }

  /* ---------- Camada ---------- */
  var Classe = null;
  function classe() {
    if (Classe) return Classe;
    var L = global.L;
    Classe = L.TileLayer.extend({
      initialize: function (tipo, opcoes) {
        this._tipo = tipo;
        this._falhas = 0;
        L.TileLayer.prototype.initialize.call(this, API + 'v1/2dtiles/{z}/{x}/{y}?session={sessao}&key={chave}', Object.assign({
          maxNativeZoom: TIPOS[tipo].zoom, maxZoom: 22, referrerPolicy: REFERENCIA, className: 'fundo-google', attribution: credito(''),
        }, opcoes));
        this._direitos = this.options.attribution;
        this.on('tileload', function () { if (this._sessao) this._falhas = 0; }, this);
        this.on('tileerror', this._erroQuadro, this);
      },
      getTileUrl: function (c) {
        if (!this._sessao || this._camadaReserva) return VAZIO;
        return L.Util.template(this._url, { z: this._getZoomForUrl(), x: c.x, y: c.y, sessao: encodeURIComponent(this._sessao), chave: encodeURIComponent(chaveGoogle()) });
      },
      onAdd: function (mapa) {
        L.TileLayer.prototype.onAdd.call(this, mapa);
        mapa.on('moveend', this._agendarCredito, this);
        this._aoVoltarRede = this._tentar.bind(this);
        global.addEventListener('online', this._aoVoltarRede);
        this._tentar();
      },
      onRemove: function (mapa) {
        mapa.off('moveend', this._agendarCredito, this);
        global.removeEventListener('online', this._aoVoltarRede);
        clearTimeout(this._relogio); clearTimeout(this._relogioCredito);
        this._tirarReserva(mapa);
        L.TileLayer.prototype.onRemove.call(this, mapa);
      },
      // a reserva acompanha a ordem do fundo
      bringToBack: function () {
        if (this._camadaReserva && this._camadaReserva.bringToBack) this._camadaReserva.bringToBack();
        return L.TileLayer.prototype.bringToBack.call(this);
      },
      mostrandoGoogle: function () { return !this._camadaReserva; },

      _tentar: function () {
        var eu = this;
        if (!eu._map || eu._tentando) return;
        clearTimeout(eu._relogio);
        eu._tentando = true;
        obterSessao(eu._tipo).then(function (s) {
          // com a reserva na tela, só volta depois de o Google responder de verdade (a sessão guardada não prova nada)
          return eu._buscarArea(s).catch(function (e) { if (eu._camadaReserva || e.motivo === 'recusa') throw e; return null; }).then(function (a) { return { sessao: s, area: a }; });
        }).then(function (r) {
          eu._tentando = false;
          if (!eu._map) return;
          var voltou = Boolean(eu._camadaReserva);
          eu._sessao = r.sessao;
          eu._falhas = 0;
          eu._renovou = false;
          eu._tirarReserva(eu._map);
          eu.redraw();
          if (r.area) eu._aplicarArea(r.area);
          if (voltou) eu.fire('fundotrocado', { google: true });
        }).catch(function (e) {
          eu._tentando = false;
          if (e.motivo === 'recusa' && !eu._renovou) {   // sessão vencida ou de outra chave: pede uma nova, uma vez
            eu._renovou = true;
            esquecerSessao(eu._tipo);
            eu._tentar();
            return;
          }
          eu._usarReserva(e.motivo || 'rede', e.message);
        });
      },

      _erroQuadro: function () {
        // um quadro sem foto é normal; vários seguidos sem nenhum chegar = o Google parou de responder
        if (!this._sessao || this._camadaReserva || ++this._falhas < FALHAS_SEGUIDAS || this._tentando) return;
        var eu = this;
        this._falhas = 0;
        this._tentando = true;
        this._buscarArea(this._sessao).then(function (a) { eu._tentando = false; eu._aplicarArea(a); }, function (e) {
          eu._tentando = false;
          if (e.motivo === 'recusa' && !eu._renovou) { eu._tentar(); return; }
          eu._usarReserva(e.motivo || 'rede', e.message);
        });
      },

      _usarReserva: function (motivo, texto) {
        var eu = this;
        if (!eu._map) return;
        clearTimeout(eu._relogio);
        eu._relogio = setTimeout(function () { eu._tentar(); }, motivo === 'recusa' ? ESPERA_RECUSA_MS : ESPERA_REDE_MS);
        if (motivo === 'recusa' && global.console) global.console.warn('[mapa do Google] ' + texto + ' — usando o mapa reserva');
        if (eu._camadaReserva && eu._motivoReserva === motivo) return;
        var nova = eu.options.reserva ? eu.options.reserva(motivo) : null;
        if (!nova) return;
        eu._tirarReserva(eu._map);
        eu._camadaReserva = nova;
        eu._motivoReserva = motivo;
        eu._trocarCredito('');
        nova.addTo(eu._map);
        if (nova.bringToBack) nova.bringToBack();
        eu.redraw();   // tira os quadros do Google (não misturar com outro mapa)
        eu.fire('fundotrocado', { google: false, motivo: motivo });
      },
      _tirarReserva: function (mapa) {
        if (!this._camadaReserva) return;
        mapa.removeLayer(this._camadaReserva);
        this._camadaReserva = null;
        this._motivoReserva = null;
        this._trocarCredito(credito(''));
      },

      // Direitos e zoom máximo da área na tela
      _buscarArea: function (sessao) {
        var b = this._map.getBounds(), z = Math.max(0, Math.min(22, Math.round(this._map.getZoom())));
        var lng = function (v) { return Math.max(-180, Math.min(180, v)).toFixed(6); }, lat = function (v) { return Math.max(-85, Math.min(85, v)).toFixed(6); };
        return pedir('tile/v1/viewport?session=' + encodeURIComponent(sessao) + '&key=' + encodeURIComponent(chaveGoogle()) + '&zoom=' + z +
          '&north=' + lat(b.getNorth()) + '&south=' + lat(b.getSouth()) + '&east=' + lng(b.getEast()) + '&west=' + lng(b.getWest()));
      },
      _agendarCredito: function () {
        var eu = this;
        clearTimeout(eu._relogioCredito);
        eu._relogioCredito = setTimeout(function () {
          if (!eu._map || !eu._sessao || eu._camadaReserva) return;
          eu._buscarArea(eu._sessao).then(function (a) { eu._aplicarArea(a); }, function () { /* fica o crédito anterior; os quadros avisam se parar */ });
        }, 900);
      },
      _aplicarArea: function (a) {
        if (!this._map || this._camadaReserva) return;
        this._trocarCredito(credito(a && a.copyright));
        var c = this._map.getCenter(), z = zoomNoPonto(a && a.maxZoomRects, c.lat, c.lng);
        if (z && z !== this.options.maxNativeZoom) {
          var antes = this._clampZoom(this._map.getZoom());
          this.options.maxNativeZoom = z;
          if (this._clampZoom(this._map.getZoom()) !== antes) this.redraw();   // só refaz se muda o que está na tela
        }
      },
      _trocarCredito: function (html) {
        if (this._direitos === html) return;
        var ctl = this._map && this._map.attributionControl;
        if (ctl) { ctl.removeAttribution(this._direitos); if (html) ctl.addAttribution(html); }
        this._direitos = html;
        this.options.attribution = html;
      },
    });
    return Classe;
  }

  // tipo: 'ruas' | 'satelite'. opcoes: { reserva: function (motivo) → camada do Leaflet }
  function camada(tipo, opcoes) { return new (classe())(tipo, opcoes || {}); }

  var publico = { disponivel: disponivel, camada: camada, _corpoSessao: corpoSessao, _sessaoValida: sessaoValida, _zoomNoPonto: zoomNoPonto, _credito: credito };
  global.MapaGoogle = publico;
  if (typeof module !== 'undefined' && module.exports) module.exports = publico;
})(typeof window !== 'undefined' ? window : globalThis);

'use strict';
(function (root) {
  const copy = {
    en: {
      skip: 'Skip to worklist',
      research: 'Research',
      title: 'Instance research worklist',
      warning: 'SYNTHETIC DATA \xB7 RESEARCH ONLY',
      disclaimer: 'Not authorized for clinical use. Backend coverage is evidence, not clinical completion. Administrative changes never close an obligation.',
      patient: 'Source-bound synthetic patient',
      refresh: 'Refresh view',
      instances: 'Obligation instances',
      uncertainty: 'Historical IDs remain visible. Source assertions do not establish biological identity or transfer administrative state.',
      next: 'Next page',
      versions: 'Accepted evidence versions',
      original: 'Original source evidence \xB7 unchanged',
      originalHint: 'Verified complete versioned snapshot. Original source language and machine codes are preserved here.',
      footer: 'Isolated synthetic engineering preview \xB7 no clinical approval',
      choose: 'Choose a synthetic patient',
      loading: 'Loading research data\u2026',
      ready: 'Research data loaded',
      error: 'Research request requires review. Refresh the view before retrying.',
      empty: 'No instances on this page.',
      count: 'Instances on this page / total',
      target: 'Target mention IDs',
      milestone: 'Required milestone',
      action: 'Required action',
      deadline: 'Deadline',
      basis: 'Deadline basis',
      coverage: 'Backend evidence coverage',
      quality: 'Evidence quality',
      admin: 'Administrative state',
      version: 'Administrative version',
      historical: 'Historical instance \xB7 identity reconciliation unresolved',
      history: 'View evidence versions',
      read: 'Read original evidence',
      save: 'Save administrative state',
      actor: 'Research actor',
      reason: 'Administrative reason',
      reasonHint: 'Enter a reason',
      new: 'New',
      acknowledged: 'Acknowledged',
      deferred: 'Deferred',
      needs_review: 'Needs review',
      supported: 'Supported',
      partial: 'Partial',
      unresolved: 'Unresolved',
      rejected: 'Rejected',
      conflicting: 'Conflicting',
      unsupported: 'Unsupported',
      unknown: 'Unrecognized value; review original evidence',
      none: 'Not established',
      source_recommendation: 'Source recommendation',
      rule_policy: 'Rule policy',
      completed: 'Performed',
      ordered: 'Ordered',
      scheduled: 'Scheduled',
      performed: 'Performed',
      result_available: 'Result available',
      result_reviewed: 'Result reviewed',
      patient_informed: 'Patient informed',
      follow_up: 'Follow-up',
      imaging: 'Imaging',
      ct: 'CT imaging',
      biopsy: 'Biopsy',
      ultrasound: 'Ultrasound',
      repeat_imaging: 'Repeat imaging',
      supported_late: 'Supported after deadline',
      not_established: 'Not established',
      asof: 'As of',
      revision: 'Report revision',
      technical: 'Obligation / rule IDs',
      synthetic: 'Synthetic patient',
      selected: 'Evidence verified',
      saving: 'Saving administrative state\u2026'
    },
    ko: {
      skip: '작업 목록으로 건너뛰기',
      research: '연구',
      title: '의무 인스턴스 연구 작업 목록',
      warning: '합성 데이터 \xB7 연구 전용',
      disclaimer: '임상 사용이 승인되지 않았습니다. 백엔드 근거 충족도는 임상 완료를 의미하지 않습니다. 관리 상태 변경으로 의무가 종결되지 않습니다.',
      patient: '출처에 연결된 합성 환자',
      refresh: '화면 새로 고침',
      instances: '의무 인스턴스',
      uncertainty: '과거 식별자도 표시됩니다. 출처의 주장은 생물학적 동일성을 확정하거나 관리 상태를 이전하지 않습니다.',
      next: '다음 페이지',
      versions: '수락된 근거 버전',
      original: '원본 출처 근거 \xB7 변경 없음',
      originalHint: '전체 버전 스냅샷 검증이 완료되었습니다. 이 영역에서는 원문의 언어와 기계 코드를 그대로 보존합니다.',
      footer: '격리된 합성 데이터 공학 미리보기 \xB7 임상 승인 없음',
      choose: '합성 환자를 선택하세요',
      loading: '연구 데이터를 불러오는 중\u2026',
      ready: '연구 데이터를 불러왔습니다',
      error: '연구 요청을 검토해야 합니다. 화면을 새로 고친 후 다시 시도하세요.',
      empty: '이 페이지에 인스턴스가 없습니다.',
      count: '현재 페이지 인스턴스 수 / 전체',
      target: '대상 언급 식별자',
      milestone: '필수 단계',
      action: '필수 조치',
      deadline: '기한',
      basis: '기한 근거',
      coverage: '백엔드 근거 충족도',
      quality: '근거 품질',
      admin: '관리 상태',
      version: '관리 버전',
      historical: '과거 인스턴스 \xB7 동일성 조정 미해결',
      history: '근거 버전 보기',
      read: '원본 근거 읽기',
      save: '관리 상태 저장',
      actor: '연구 담당자',
      reason: '관리 사유',
      reasonHint: '사유를 입력하세요',
      new: '신규',
      acknowledged: '확인됨',
      deferred: '보류됨',
      needs_review: '검토 필요',
      supported: '뒷받침됨',
      partial: '일부 충족',
      unresolved: '미해결',
      rejected: '거부됨',
      conflicting: '상충됨',
      unsupported: '뒷받침되지 않음',
      unknown: '알 수 없는 값입니다. 원본 근거를 검토하세요',
      none: '확정되지 않음',
      source_recommendation: '출처 권고',
      rule_policy: '규칙 정책',
      completed: '시행됨',
      ordered: '처방됨',
      scheduled: '예약됨',
      performed: '시행됨',
      result_available: '결과 확인 가능',
      result_reviewed: '결과 검토됨',
      patient_informed: '환자에게 통지됨',
      follow_up: '추적 관찰',
      imaging: '영상 검사',
      ct: '컴퓨터 단층 촬영',
      biopsy: '생검',
      ultrasound: '초음파',
      repeat_imaging: '영상 재검사',
      supported_late: '기한 이후 뒷받침됨',
      not_established: '확정되지 않음',
      asof: '평가 기준 시각',
      revision: '보고서 개정 식별자',
      technical: '의무 / 규칙 식별자',
      synthetic: '합성 환자',
      selected: '근거 검증 완료',
      saving: '관리 상태를 저장하는 중\u2026'
    }
  };
  Object.assign(copy.en, {
    mri: 'MRI', ct: 'CT', ultrasound: 'Ultrasound', xray: 'X-ray', pet: 'PET',
    specialist_referral: 'Specialist referral', communicate: 'Communication',
    pathology_review: 'Pathology review', review_requested: 'Human review requested',
    no_qualifying_candidate: 'No qualifying candidate',
    target_reference_unverified: 'Target reference unverified',
    patient_a: 'Synthetic patient A',
    patient_b: 'Synthetic patient B',
    patient_c: 'Synthetic patient C',
    language_en: 'English',
    language_ko: 'Korean',
    followup_recommended: 'Follow-up recommended',
    order_placed: 'Order placed',
    appointment_scheduled: 'Appointment scheduled',
    sampling_performed: 'Sampling performed',
    final_result_available: 'Final result available',
    pathology_result_available: 'Pathology result available',
    care_plan_documented: 'Care plan documented',
    core_needle_biopsy: 'Core needle biopsy',
    fine_needle_aspiration: 'Fine needle aspiration',
    specialist_review: 'Specialist review',
    biopsy_unspecified: 'Biopsy, method unspecified',
    not_assessed: 'Not assessed',
    timeliness_unresolved: 'Timeliness unresolved',
    reasons: 'Evidence assessment reasons',
    source: 'Source namespace',
    no_eligible_candidate: 'No eligible candidate',
    no_candidates: 'No candidates'
  });
  Object.assign(copy.ko, {
    mri: '자기공명영상', ct: '컴퓨터단층촬영', ultrasound: '초음파', xray: '엑스선', pet: '양전자방출단층촬영',
    specialist_referral: '전문의 의뢰', communicate: '정보 전달',
    pathology_review: '병리 검토', review_requested: '사람의 검토 요청됨',
    no_qualifying_candidate: '조건을 충족하는 후보 없음',
    target_reference_unverified: '대상 참조 미검증',
    patient_a: '합성 환자 A',
    patient_b: '합성 환자 B',
    patient_c: '합성 환자 C',
    language_en: '영어',
    language_ko: '한국어',
    followup_recommended: '추적 관찰 권고',
    order_placed: '검사 처방됨',
    appointment_scheduled: '진료 예약됨',
    sampling_performed: '검체 채취 시행됨',
    final_result_available: '최종 결과 확인 가능',
    pathology_result_available: '병리 결과 확인 가능',
    care_plan_documented: '진료 계획 기록됨',
    core_needle_biopsy: '중심부 바늘 생검',
    fine_needle_aspiration: '세침 흡인 검사',
    specialist_review: '전문의 검토',
    biopsy_unspecified: '생검 \xB7 방법 미지정',
    not_assessed: '평가되지 않음',
    timeliness_unresolved: '시기 적절성 미해결',
    reasons: '근거 평가 사유',
    source: '출처 네임스페이스',
    no_eligible_candidate: '적합한 후보 없음',
    no_candidates: '후보 없음'
  });
  const STATES = [
    'new',
    'acknowledged',
    'deferred',
    'needs_review'
  ];
  // The wire reader remains bounded; larger accepted artifacts arrive only as
  // version-bound chunks and are displayed after complete byte/hash verification.
  const WIRE_BYTES = 512000;
  const ARTIFACT_BYTES = 20000000;
  const CHUNK_BYTES = 48000;
  const MAX_CHUNKS = Math.ceil(ARTIFACT_BYTES / CHUNK_BYTES);
  async function readEnvelope(response) {
    if (!response.body?.getReader) {
      const value = await response.json();
      if (new TextEncoder().encode(JSON.stringify(value)).length > WIRE_BYTES)
        throw Error('oversized');
      return value;
    }
    const reader = response.body.getReader(), parts = [];
    let length = 0;
    while (true) {
      const part = await reader.read();
      if (part.done) break;
      length += part.value.length;
      if (length > WIRE_BYTES) {
        await reader.cancel();
        throw Error('oversized');
      }
      parts.push(part.value);
    }
    const bytes = new Uint8Array(length);
    let offset = 0;
    for (const part of parts) { bytes.set(part, offset); offset += part.length; }
    return JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
  }
  async function verifyEvidence(chunks, crypto) {
    if (!chunks.length || chunks.length > MAX_CHUNKS)
      throw Error('invalid');
    const first = chunks[0], total = first.total_bytes;
    if (!Number.isInteger(total) || total < 0 || total > ARTIFACT_BYTES)
      throw Error('oversized');
    const bytes = new Uint8Array(total);
    let offset = 0;
    for (let i = 0; i < chunks.length; i++) {
      const c = chunks[i];
      if (c.encoding !== 'base64' || c.offset !== offset || c.total_bytes !== total || c.content_sha256 !== first.content_sha256 || typeof c.data !== 'string' || c.data.length > 64000 || !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(c.data))
        throw Error('invalid');
      const raw = typeof atob === 'function' ? atob(c.data) : Buffer.from(c.data, 'base64').toString('binary');
      if (raw.length > CHUNK_BYTES || offset + raw.length > total)
        throw Error('invalid');
      for (let j = 0; j < raw.length; j++)
        bytes[offset + j] = raw.charCodeAt(j);
      offset += raw.length;
      if (c.next_offset !== (offset === total ? null : offset) || !raw.length && offset !== total)
        throw Error('invalid');
    }
    if (offset !== total || chunks[chunks.length - 1].next_offset !== null)
      throw Error('invalid');
    const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), v => v.toString(16).padStart(2, '0')).join('');
    if (hash !== first.content_sha256)
      throw Error('invalid');
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  }
  function createClient({fetch, crypto, changed}) {
    const state = {
      patients: [],
      patientId: '',
      items: [],
      history: [],
      evidence: '',
      status: 'choose',
      view_id: '',
      next_cursor: null,
      history_next: null,
      total: 0,
      source_namespace: '',
      busy: false,
      selected: ''
    };
    let generation = 0, serial = 0;
    const controllers = new Set(), tickets = {};
    function emit() {
      changed(state);
    }
    function clear() {
      generation++;
      for (const c of controllers)
        c.abort();
      controllers.clear();
      state.items = [];
      state.patientId = '';
      state.source_namespace = '';
      state.status = 'choose';
      state.history = [];
      state.evidence = '';
      state.view_id = '';
      state.next_cursor = null;
      state.history_next = null;
      state.selected = '';
      state.total = 0;
      state.busy = false;
      emit();
    }
    async function run(kind, path, options = {}, apply) {
      const gen = generation, ticket = ++serial;
      tickets[kind] = ticket;
      const controller = new AbortController();
      controllers.add(controller);
      state.status = kind === 'workflow' ? 'saving' : 'loading';
      state.busy = true;
      emit();
      const valid = () => gen === generation && tickets[kind] === ticket;
      try {
        const response = await fetch('/research/v1/' + path, {
          ...options,
          signal: controller.signal,
          credentials: 'omit',
          cache: 'no-store',
          redirect: 'error'
        });
        if (!valid())
          return;
        const value = await readEnvelope(response);
        if (!valid())
          return;
        if (!response.ok || value.clinical_use_authorized !== false || value.authorizes_closure !== false)
          throw Error('invalid');
        await apply(value, valid);
        if (valid())
          state.status = 'ready';
      } catch (error) {
        if (valid()) {
          state.status = 'error';
          if (kind === 'evidence')
            state.evidence = '';
        }
      } finally {
        controllers.delete(controller);
        if (valid()) {
          state.busy = false;
          emit();
        }
      }
    }
    const qs = x => new URLSearchParams(Object.entries(x).filter(([, value]) => value !== '' && value !== null && value !== undefined)).toString();
    const api = {
      state,
      loadPatients: () => run('patients', 'patients', {}, v => {
        state.patients = v.items || [];
      }),
      selectPatient(id) {
        clear();
        state.patientId = id;
        return id ? api.page() : Promise.resolve();
      },
      page(cursor = '') {
        state.items = [];
        state.history = [];
        state.evidence = '';
        state.selected = '';
        tickets.history = ++serial;
        tickets.evidence = ++serial;
        tickets.workflow = ++serial;
        return run('page', 'worklist?' + qs({
          patient_id: state.patientId,
          cursor,
          limit: 10
        }), {}, v => {
          state.items = v.items || [];
          state.source_namespace = v.source_namespace || '';
          state.view_id = v.view_id;
          state.next_cursor = v.next_cursor;
          state.total = v.total;
        });
      },
      history(id, cursor = '') {
        state.evidence = '';
        state.history = [];
        state.selected = id;
        tickets.evidence = ++serial;
        return run('history', 'history?' + qs({
          patient_id: state.patientId,
          obligation_id: id,
          view_id: state.view_id,
          cursor,
          limit: 10
        }), {}, v => {
          state.history = v.items || [];
          state.history_next = v.next_cursor;
        });
      },
      evidence(id, snapshot) {
        state.evidence = '';
        state.selected = id;
        const chunks = [];
        const patient = state.patientId;
        return run('evidence', 'evidence?' + qs({
          patient_id: patient,
          obligation_id: id,
          snapshot_id: snapshot,
          offset: 0,
          limit: 48000
        }), {}, async (v, valid) => {
          let offset = 0;
          while (true) {
            if (!valid())
              return;
            if (v.patient_id !== patient || v.obligation_id !== id || v.snapshot_id !== snapshot)
              throw Error('invalid');
            chunks.push(v);
            if (!Number.isInteger(v.total_bytes) || v.total_bytes < 0 || v.total_bytes > ARTIFACT_BYTES)
              throw Error('oversized');
            if (v.next_offset === null)
              break;
            if (!Number.isInteger(v.next_offset) || v.next_offset <= offset || v.next_offset > ARTIFACT_BYTES || chunks.length >= MAX_CHUNKS)
              throw Error('invalid');
            offset = v.next_offset;
            const controller = new AbortController();
            controllers.add(controller);
            try {
              const r = await fetch('/research/v1/evidence?' + qs({
                patient_id: patient,
                obligation_id: id,
                snapshot_id: snapshot,
                offset,
                limit: 48000
              }), {
                signal: controller.signal,
                credentials: 'omit',
                cache: 'no-store',
                redirect: 'error'
              });
              if (!valid())
                return;
              v = await readEnvelope(r);
              if (!valid())
                return;
              if (!r.ok || v.clinical_use_authorized !== false || v.authorizes_closure !== false)
                throw Error('invalid');
            } finally {
              controllers.delete(controller);
            }
          }
          const text = await verifyEvidence(chunks, crypto);
          if (valid()) {
            state.evidence = text;
            state.status = 'selected';
          }
        });
      },
      async workflow(row) {
        if (!STATES.includes(row.state))
          throw Error('invalid');
        return run('workflow', 'workflow', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            patient_id: state.patientId,
            obligation_id: row.obligation_id,
            view_id: state.view_id,
            expected_version: row.expected_version,
            state: row.state,
            actor: row.actor,
            reason: row.reason
          })
        }, async (v, valid) => {
          if (valid())
            await api.page();
        });
      },
      cancel() {
        clear();
        state.patientId = '';
      }
    };
    return api;
  }
  if (typeof module !== 'undefined')
    module.exports = {
      copy,
      createClient,
      verifyEvidence
    };
  if (!root.document)
    return;
  const doc = root.document, $ = id => doc.getElementById(id);
  let lang = 'en', client;
  const tr = key => Object.hasOwn(copy[lang], key) ? copy[lang][key] : copy[lang].unknown;
  function node(tag, text, cls) {
    const e = doc.createElement(tag);
    if (text !== undefined)
      e.textContent = text;
    if (cls)
      e.className = cls;
    return e;
  }
  function button(text, click) {
    const b = node('button', text);
    b.addEventListener('click', click);
    return b;
  }
  function pair(dl, key, value) {
    dl.append(node('dt', tr(key)), node('dd', value));
  }
  function render(s) {
    doc.documentElement.lang = lang;
    doc.title = tr('title') + ' \xB7 ClinLoop AI';
    doc.querySelectorAll('[data-copy]').forEach(e => e.textContent = tr(e.dataset.copy));
    for (const l of ['en', 'ko']) {
      $(l).setAttribute('aria-pressed', String(l === lang));
      $(l).textContent = tr('language_' + l);
      $(l).lang = lang;
    }
    doc.querySelector('nav').setAttribute('aria-label', lang === 'ko' ? '언어' : 'Language');
    const selection = $('patient').value;
    $('patient').replaceChildren();
    const placeholder = node('option', tr('choose'));
    placeholder.value = '';
    $('patient').append(placeholder);
    s.patients.forEach((p, i) => {
      const o = node('option', tr(p.label_key));
      o.value = p.patient_id;
      $('patient').append(o);
    });
    $('patient').value = s.patientId || selection;
    $('status').textContent = tr(s.status);
    $('refresh').disabled = !s.patientId || s.busy;
    $('count').textContent = tr('count') + ': ' + s.items.length + ' / ' + (s.total || 0);
    $('items').replaceChildren();
    if (!s.items.length)
      $('items').append(node('p', tr('empty')));
    s.items.forEach(row => {
      const article = node('article', undefined, 'instance');
      article.append(node('h3', row.rule_id));
      if (row.historical_only)
        article.append(node('p', tr('historical'), 'historical'));
      const dl = node('dl');
      pair(dl, 'source', s.source_namespace);
      pair(dl, 'technical', row.obligation_id + ' / ' + row.rule_id);
      pair(dl, 'target', (row.target_mention_ids || []).join(', '));
      pair(dl, 'milestone', tr(row.required_milestone));
      pair(dl, 'action', tr(row.required_action));
      pair(dl, 'deadline', row.deadline?.due_at || tr('none'));
      pair(dl, 'basis', tr(row.deadline?.basis));
      pair(dl, 'coverage', tr(row.coverage_status));
      pair(dl, 'quality', tr(row.quality_state));
      pair(dl, 'reasons', (row.reasons || []).map(tr).join('; ') || tr('none'));
      pair(dl, 'admin', tr(row.workflow?.state));
      pair(dl, 'version', String(row.workflow?.version ?? 0));
      article.append(dl);
      const admin = node('div', undefined, 'state'), actions = node('div', undefined, 'actions');
      const select = node('select');
      STATES.forEach(key => {
        const option = node('option', tr(key));
        option.value = key;
        select.append(option);
      });
      select.value = row.workflow?.state || 'new';
      const actor = node('input'), reason = node('input');
      actor.maxLength = 120;
      reason.maxLength = 500;
      actor.required = true;
      reason.required = true;
      for (const [key, control] of [
          [
            'admin',
            select
          ],
          [
            'actor',
            actor
          ],
          [
            'reason',
            reason
          ]
        ]) {
        const label = node('label', tr(key));
        label.append(control);
        actions.append(label);
      }
      const save = button(tr('save'), () => {
        if (!actor.reportValidity() || !reason.reportValidity())
          return;
        return client.workflow({
          obligation_id: row.obligation_id,
          expected_version: row.workflow?.version ?? 0,
          state: select.value,
          actor: actor.value,
          reason: reason.value
        });
      });
      save.disabled = s.busy;
      actions.append(save);
      admin.append(actions);
      article.append(admin, button(tr('history') + ' (' + (row.history_count || 0) + ')', () => client.history(row.obligation_id)), button(tr('read'), () => client.evidence(row.obligation_id, row.latest_snapshot_id)));
      $('items').append(article);
    });
    $('next').hidden = !s.next_cursor;
    $('next').disabled = s.busy;
    $('details').hidden = !s.selected && !s.evidence;
    $('history').replaceChildren();
    s.history.forEach(h => {
      const p = node('p');
      p.append(node('span', (h.as_of || '') + ' \xB7 ' + tr(h.coverage_status) + ' '), button(tr('read'), () => client.evidence(s.selected, h.snapshot_id)));
      $('history').append(p);
    });
    $('history-next').hidden = !s.history_next;
    $('evidence').textContent = s.evidence;
  }
  client = createClient({
    fetch: root.fetch.bind(root),
    crypto: root.crypto,
    changed: render
  });
  for (const l of [
      'en',
      'ko'
    ])
    $(l).addEventListener('click', () => {
      lang = l;
      render(client.state);
    });
  $('patient').addEventListener('change', () => client.selectPatient($('patient').value));
  $('refresh').addEventListener('click', () => client.selectPatient(client.state.patientId));
  $('next').addEventListener('click', () => client.page(client.state.next_cursor));
  $('history-next').addEventListener('click', () => client.history(client.state.selected, client.state.history_next));
  root.addEventListener('pagehide', () => client.cancel());
  render(client.state);
  client.loadPatients();
}(typeof window === 'undefined' ? globalThis : window));

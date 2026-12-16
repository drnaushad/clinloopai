"""Independent T09 copied-synthetic persistence acceptance.

The semantic reference was frozen before production code. Pipeline tests use
actual T06 -> T08 packets; no serialized artifact is promoted to trusted input.
"""
from copy import deepcopy
from datetime import timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3

import pytest

from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.instance_migration import migrate_copy, backup_copy, rollback_copy

_spec = importlib.util.spec_from_file_location('t09_source_packets', Path(__file__).with_name('t07_cases.py'))
_packets = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_packets)
SOURCE, OTHER, AS_OF = _packets.SOURCE, _packets.OTHER, _packets.AS_OF
REFERENCE = Path(__file__).parent / 'fixtures/t09_persistence_reference.json'
FROZEN_SHA = '8fbdb4aaa73043386bbff0eebd6f186abde4acdd142f82728b0a50cd347aae3d'


def packet(variant='one_procedure_both'):
    return deepcopy(_packets.make_case(variant)[2])


def revised_packet(variant):
    """Changed source facts are new versions, never same-version replacement."""
    original={(r['resourceType'],r['id']):r for e in packet()['entry'] for r in [e['resource']]}
    data=packet(variant)
    for entry in data['entry']:
        row=entry['resource']; prior=original.get((row['resourceType'],row['id']))
        if prior is not None and row!=prior and row.get('meta',{}).get('versionId')==prior.get('meta',{}).get('versionId'):
            row['meta']['versionId']='2'
    return data


def snapshot(data=None, *, source=SOURCE, patient='p', as_of=AS_OF):
    return analyse_snapshot(packet() if data is None else data, source, patient, as_of=as_of)


def two_targets():
    return {'resourceType':'Bundle', 'type':'collection', 'entry':[
        {'resource':_packets.resource('Patient','p')},
        {'resource':_packets.resource('DiagnosticReport','report',status='final',
          issued='2026-11-01T00:00:00Z',conclusion=(
          'Left breast mass A 12 mm. Biopsy of mass A is recommended. '
          'Left breast mass B 8 mm. Biopsy of mass B is recommended.'))}]}


def ids(s):
    return [r['obligation_id'] for r in s.to_dict()['detector']['rows']]


def rows(path, table):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT * FROM '+table+' ORDER BY rowid').fetchall()


def legacy(path, source=SOURCE):
    store=LoopStore(str(path),source_identity=source)
    with store.atomic():
        for suffix in ('original','ambiguous'):
            key='p|R018|'+suffix
            store._db.execute('INSERT INTO loops(loop_key,patient_id,rule_id,workflow_state,owner) VALUES (?,?,?,?,?)',
                              (key,'p','R018','acknowledged','synthetic-reviewer'))
            store._audit('synthetic-reviewer','reviewer','loop_opened',key,{'synthetic':True})
    store._db.close()
    return path


@pytest.fixture
def copied(tmp_path):
    original=legacy(tmp_path/'original.db')
    destination=tmp_path/'t09.db'
    migrate_copy(str(original),str(destination),SOURCE)
    return original,destination


@pytest.fixture
def store(copied):
    instance=ResearchInstanceStore(str(copied[1]),SOURCE)
    yield instance
    instance.close()


def test_t09_independent_reference_frozen():
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest()==FROZEN_SHA
    reference=json.loads(REFERENCE.read_text())
    assert len(reference['cases'])==28
    assert reference['acceptance_mapping']['M04']==['t09-08','t09-16','t09-17','t09-28']


def test_t09_copy_migration_preserves_legacy_tables_and_source(copied):
    original,migrated=copied
    assert rows(original,'loops')==rows(migrated,'loops')
    assert rows(original,'audit_log')==rows(migrated,'audit_log')[:len(rows(original,'audit_log'))]
    assert rows(original,'source_compartment')==rows(migrated,'source_compartment')
    with sqlite3.connect(original) as db:
        assert not [x for x, in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if x.startswith('t09_')]


@pytest.mark.parametrize('operation',['migrate','backup','rollback'])
def test_t09_copy_never_overwrites_existing_destination(copied,tmp_path,operation):
    original,migrated=copied
    destination=tmp_path/'do-not-overwrite.db';destination.write_bytes(b'KEEP EXACTLY')
    with pytest.raises((ValueError,FileExistsError)):
        if operation=='migrate':migrate_copy(str(original),str(destination),SOURCE)
        elif operation=='backup':backup_copy(str(migrated),str(destination))
        else:rollback_copy(str(migrated),str(destination))
    assert destination.read_bytes()==b'KEEP EXACTLY'


def test_t09_store_does_not_create_or_migrate_database(tmp_path):
    path=tmp_path/'missing.db'
    with pytest.raises((ValueError,FileNotFoundError)):
        ResearchInstanceStore(str(path),SOURCE)
    assert not path.exists()


def test_t09_same_rule_workflow_and_exact_replay(store):
    initial=snapshot(two_targets());target_ids=ids(initial)
    assert len(target_ids)==2
    assert {r['rule_id'] for r in initial.to_dict()['detector']['rows']}=={'R018'}
    sid=store.ingest(initial,expected_head=None)
    assert sid==initial.to_dict()['snapshot_id']
    a,b=target_ids
    assert store.workflow('p',a)['state']=='new'
    version=store.workflow('p',a)['version']
    store.set_workflow('p',a,'acknowledged',expected_version=version,actor='reviewer',reason='synthetic review')
    assert store.workflow('p',a)['state']=='acknowledged'
    assert store.workflow('p',b)['state']=='new'
    history=deepcopy(store.history('p'))
    assert store.ingest(initial,expected_head=sid)==sid
    assert store.history('p')==history
    assert store.workflow('p',a)['state']=='acknowledged'
    assert store.load('p')==initial.to_dict()


def test_t09_restart_reconstructs_complete_snapshot_and_workflow(copied):
    path=copied[1];initial=snapshot(two_targets());a,b=ids(initial)
    first=ResearchInstanceStore(str(path),SOURCE)
    sid=first.ingest(initial,expected_head=None)
    first.set_workflow('p',a,'deferred',expected_version=first.workflow('p',a)['version'],actor='reviewer',reason='synthetic')
    first.close()
    second=ResearchInstanceStore(str(path),SOURCE)
    try:
        assert second.head('p')==sid
        assert second.load('p',sid)==initial.to_dict()
        assert second.workflow('p',a)['state']=='deferred'
        assert second.workflow('p',b)['state']=='new'
        assert second.verify_integrity() is True
    finally:second.close()


def test_t09_workflow_compare_and_swap_and_no_clinical_closure(store):
    initial=snapshot();oid=ids(initial)[0];store.ingest(initial,expected_head=None)
    version=store.workflow('p',oid)['version']
    store.set_workflow('p',oid,'acknowledged',expected_version=version,actor='reviewer',reason='reviewed')
    before=deepcopy(store.workflow('p',oid))
    with pytest.raises(ValueError):
        store.set_workflow('p',oid,'deferred',expected_version=version,actor='other',reason='stale')
    for state in ('closed','closed_by_clinician','resolved','resolved_by_engine'):
        with pytest.raises(ValueError):
            store.set_workflow('p',oid,state,expected_version=before['version'],actor='reviewer',reason='not authorized')
    assert store.workflow('p',oid)==before


def test_t09_wrong_source_and_patient_rejected(store):
    initial=snapshot();store.ingest(initial,expected_head=None)
    with pytest.raises(ValueError):store.ingest(snapshot(source=OTHER),expected_head=None)
    oid=ids(initial)[0]
    with pytest.raises((ValueError,KeyError)):
        store.set_workflow('q',oid,'acknowledged',expected_version=0,actor='reviewer',reason='wrong patient')
    assert store.workflow('p',oid)['state']=='new'


def test_t09_stale_head_and_earlier_asof_refused(store):
    initial=snapshot();sid=store.ingest(initial,expected_head=None)
    newer=snapshot(revised_packet('only_a'),as_of=AS_OF+timedelta(days=1))
    with pytest.raises(ValueError):store.ingest(newer,expected_head=None)
    assert store.head('p')==sid
    latest=store.ingest(newer,expected_head=sid)
    with pytest.raises(ValueError):store.ingest(snapshot(revised_packet('cancelled')),expected_head=latest)
    assert store.head('p')==latest
    assert store.load('p',sid)==initial.to_dict()


def test_t09_actual_c09_reassessment_keeps_original_support_witness(store):
    supported=snapshot();sid=store.ingest(supported,expected_head=None);oid=ids(supported)[0]
    store.set_workflow('p',oid,'acknowledged',expected_version=store.workflow('p',oid)['version'],actor='reviewer',reason='source checked')
    corrected=snapshot(revised_packet('cancelled'),as_of=AS_OF+timedelta(days=1))
    assert ids(corrected)==[oid]
    assert corrected.to_dict()['detector']['rows'][0]['status']=='rejected'
    store.ingest(corrected,expected_head=sid)
    assert store.load('p')==corrected.to_dict()
    assert store.load('p',sid)==supported.to_dict()
    assert store.workflow('p',oid)['state']=='acknowledged'
    assert store.load('p')['authorizes_closure'] is False


def test_t09_M04_report_revision_preserves_original_workflow_without_guessed_carryover(store):
    data=two_targets();old=snapshot(data);old_ids=ids(old);sid=store.ingest(old,expected_head=None)
    original_workflow={}
    for oid,state in zip(old_ids,('acknowledged','deferred')):
        store.set_workflow('p',oid,state,expected_version=store.workflow('p',oid)['version'],actor='reviewer',reason='explicit original target review')
        original_workflow[oid]=deepcopy(store.workflow('p',oid))
    report=data['entry'][1]['resource'];report['meta']['versionId']='2';report['status']='corrected'
    report['conclusion']=report['conclusion'].replace('mass A 12 mm','mass A 14 mm')
    amended=snapshot(data,as_of=AS_OF+timedelta(days=1));new_ids=ids(amended)
    # T05 is report-revision anchored: even textually unchanged B gets a new ID.
    # T09 must preserve B's original state; it cannot silently guess equivalence.
    assert set(old_ids).isdisjoint(new_ids)
    store.ingest(amended,expected_head=sid)
    assert store.load('p',sid)==old.to_dict()
    assert {oid:store.workflow('p',oid) for oid in old_ids}==original_workflow
    assert all(store.workflow('p',oid)['state']=='new' for oid in new_ids)


def test_t09_wire_dict_not_trusted_and_return_values_are_isolated(store):
    initial=snapshot();sid=store.ingest(initial,expected_head=None)
    for untrusted in (initial.to_dict(),initial.dumps()):
        with pytest.raises((ValueError,TypeError,AttributeError)):
            store.ingest(untrusted,expected_head=sid)
    value=store.load('p');value['detector']['rows'].clear();value['graph']['nodes'].clear()
    assert store.load('p')==initial.to_dict()


def test_t09_ambiguous_legacy_rows_remain_unmapped(store):
    initial=snapshot(two_targets());store.ingest(initial,expected_head=None)
    links=store.legacy_links()
    assert len(links)==2
    assert all(row.get('obligation_id') is None for row in links)
    assert all(row.get('status')=='unresolved' for row in links)


def test_t09_late_support_retains_workflow_and_prior_unsupported_snapshot(store):
    data=packet();data['entry']=[x for x in data['entry'] if x['resource']['resourceType']!='Procedure']
    before=snapshot(data);oid=ids(before)[0];sid=store.ingest(before,expected_head=None)
    assert before.to_dict()['detector']['rows'][0]['status']=='unsupported'
    store.set_workflow('p',oid,'needs_review',expected_version=store.workflow('p',oid)['version'],actor='reviewer',reason='awaiting evidence')
    supported=snapshot(as_of=AS_OF+timedelta(days=1))
    assert ids(supported)==[oid]
    assert supported.to_dict()['detector']['rows'][0]['status']=='supported'
    store.ingest(supported,expected_head=sid)
    assert store.load('p')==supported.to_dict()
    assert store.load('p',sid)==before.to_dict()
    assert store.workflow('p',oid)['state']=='needs_review'


def test_t09_amendment_does_not_choose_arbitrary_latest_source_winner(store):
    before=snapshot();sid=store.ingest(before,expected_head=None)
    amendment=snapshot(packet('amended_conflict'),as_of=AS_OF+timedelta(days=1))
    assert amendment.to_dict()['detector']['rows'][0]['status']=='conflicting'
    store.ingest(amendment,expected_head=sid)
    assert store.load('p')==amendment.to_dict()
    assert store.load('p',sid)==before.to_dict()
    originals=[n['data']['original_resource'] for n in store.load('p')['graph']['nodes']
               if n['kind']=='SourceResource' and 'original_resource' in n['data']]
    assert any(r.get('status')=='corrected' for r in originals)


def test_t09_bound_source_cannot_be_reassigned(copied):
    before=rows(copied[1],'source_compartment')
    with pytest.raises(ValueError):ResearchInstanceStore(str(copied[1]),OTHER)
    assert rows(copied[1],'source_compartment')==before


def test_t09_backup_and_rollback_copy_preserve_original_legacy_records(copied,tmp_path):
    original,migrated=copied
    active=ResearchInstanceStore(str(migrated),SOURCE)
    initial=snapshot();sid=active.ingest(initial,expected_head=None)
    backup=tmp_path/'online-backup.db'
    backup_copy(str(migrated),str(backup))
    preserved=ResearchInstanceStore(str(backup),SOURCE)
    try:
        assert preserved.load('p',sid)==initial.to_dict()
        assert preserved.verify_integrity() is True
    finally:preserved.close();active.close()
    rollback=tmp_path/'rolled-back.db'
    rollback_copy(str(migrated),str(rollback))
    assert rows(rollback,'loops')==rows(original,'loops')
    old_audit=rows(original,'audit_log')
    assert rows(rollback,'audit_log')[:len(old_audit)]==old_audit
    assert rows(rollback,'source_compartment')==rows(original,'source_compartment')


def test_t09_two_handles_stale_snapshot_writer_loses_without_partial_records(copied):
    first=ResearchInstanceStore(str(copied[1]),SOURCE)
    second=ResearchInstanceStore(str(copied[1]),SOURCE)
    try:
        initial=snapshot();sid=first.ingest(initial,expected_head=None)
        winner=snapshot(revised_packet('only_a'),as_of=AS_OF+timedelta(days=1))
        loser=snapshot(revised_packet('cancelled'),as_of=AS_OF+timedelta(days=2))
        first.ingest(winner,expected_head=sid)
        history=deepcopy(first.history('p'))
        with pytest.raises(ValueError):second.ingest(loser,expected_head=sid)
        assert second.load('p')==winner.to_dict()
        assert second.history('p')==history
        assert first.verify_integrity() is True
    finally:first.close();second.close()


def test_t09_two_handles_workflow_cas_survives_restart(copied):
    first=ResearchInstanceStore(str(copied[1]),SOURCE)
    second=ResearchInstanceStore(str(copied[1]),SOURCE)
    try:
        initial=snapshot();oid=ids(initial)[0];first.ingest(initial,expected_head=None)
        version=first.workflow('p',oid)['version']
        first.set_workflow('p',oid,'acknowledged',expected_version=version,actor='one',reason='first review')
        before=first.workflow('p',oid)
        with pytest.raises(ValueError):
            second.set_workflow('p',oid,'deferred',expected_version=version,actor='two',reason='stale review')
        assert second.workflow('p',oid)==before
    finally:first.close();second.close()
    restarted=ResearchInstanceStore(str(copied[1]),SOURCE)
    try:assert restarted.workflow('p',oid)==before
    finally:restarted.close()


def test_t09_explicit_source_revision_relation_is_reviewable_without_state_transfer(store):
    before=snapshot(two_targets());sid=store.ingest(before,expected_head=None);old_id=ids(before)[0]
    store.set_workflow('p',old_id,'deferred',expected_version=store.workflow('p',old_id)['version'],actor='reviewer',reason='original target review')
    original=store.workflow('p',old_id)
    data=two_targets();report=data['entry'][1]['resource'];report['meta']['versionId']='2';report['status']='corrected'
    report['conclusion']=report['conclusion'].replace('12 mm','14 mm')
    after=snapshot(data,as_of=AS_OF+timedelta(days=1));store.ingest(after,expected_head=sid);new_id=ids(after)[0]
    relation=store.relate('p',old_id,new_id,'amends',evidence_ref='DiagnosticReport/report/_history/2',actor='reviewer')
    assert relation['old_id']==old_id and relation['new_id']==new_id
    assert relation['status']=='source_asserted'
    assert relation['evidence_ref']=='DiagnosticReport/report/_history/2'
    assert relation['actor']=='reviewer'
    assert relation in store.relations('p')
    assert store.workflow('p',old_id)==original
    assert store.workflow('p',new_id)['state']=='new'
    assert store.load('p')==after.to_dict()
    assert store.load('p',sid)==before.to_dict()


def test_t09_relationship_requires_present_versioned_source_and_valid_endpoints(store):
    before=snapshot(two_targets());store.ingest(before,expected_head=None);a,b=ids(before)
    for evidence in ('DiagnosticReport/report','DiagnosticReport/report/_history/999','invented'):
        with pytest.raises(ValueError):store.relate('p',a,b,'unchanged_target',evidence_ref=evidence,actor='reviewer')
    with pytest.raises(ValueError):
        store.relate('p',a,'invented-obligation','supersedes',evidence_ref='DiagnosticReport/report/_history/1',actor='reviewer')
    assert store.relations('p')==[]


def test_t09_unbound_legacy_copy_cannot_guess_source_namespace(tmp_path):
    original=legacy(tmp_path/'unbound.db',source=None)
    before=original.read_bytes();destination=tmp_path/'guessed-source.db'
    with pytest.raises(ValueError):migrate_copy(str(original),str(destination),SOURCE)
    assert original.read_bytes()==before
    assert not destination.exists()


def test_t09_same_version_different_source_content_refused_even_with_later_asof(store):
    before=snapshot();sid=store.ingest(before,expected_head=None)
    forged_revision=snapshot(packet('cancelled'),as_of=AS_OF+timedelta(days=1))
    with pytest.raises(ValueError):store.ingest(forged_revision,expected_head=sid)
    assert store.load('p')==before.to_dict()
    assert store.head('p')==sid


def test_t09_simultaneous_snapshot_writers_have_exactly_one_cas_winner(copied):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    initial=snapshot();seed=ResearchInstanceStore(str(copied[1]),SOURCE)
    sid=seed.ingest(initial,expected_head=None);seed.close()
    writers=[ResearchInstanceStore(str(copied[1]),SOURCE) for _ in range(2)]
    alternatives=[snapshot(revised_packet('only_a'),as_of=AS_OF+timedelta(days=1)),
                  snapshot(revised_packet('cancelled'),as_of=AS_OF+timedelta(days=1))]
    barrier=Barrier(2)
    def submit(index):
        barrier.wait(timeout=10)
        try:return ('accepted',writers[index].ingest(alternatives[index],expected_head=sid))
        except ValueError:return ('rejected',None)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(submit,range(2)))
        assert sorted(kind for kind,_ in results)==['accepted','rejected']
        winner=next(value for kind,value in results if kind=='accepted')
        assert writers[0].head('p')==winner
        assert len(writers[0].history('p'))==2
        assert writers[0].verify_integrity() is True
        assert writers[0].load('p',sid)==initial.to_dict()
    finally:
        for writer in writers:writer.close()


def test_t09_simultaneous_workflow_writers_have_exactly_one_cas_winner(copied):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    initial=snapshot();seed=ResearchInstanceStore(str(copied[1]),SOURCE)
    seed.ingest(initial,expected_head=None);oid=ids(initial)[0];version=seed.workflow('p',oid)['version'];seed.close()
    writers=[ResearchInstanceStore(str(copied[1]),SOURCE) for _ in range(2)]
    barrier=Barrier(2)
    def submit(index):
        barrier.wait(timeout=10)
        try:
            writers[index].set_workflow('p',oid,('acknowledged','deferred')[index],expected_version=version,actor=str(index),reason='simultaneous synthetic review')
            return True
        except ValueError:return False
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(submit,range(2)))
        assert sorted(results)==[False,True]
        winner=writers[0].workflow('p',oid)
        assert winner['version']==version+1
        assert winner['state']==('acknowledged','deferred')[results.index(True)]
        assert writers[0].verify_integrity() is True
    finally:
        for writer in writers:writer.close()


def test_t09_content_tampering_is_blocked_or_detected(copied):
    path=copied[1];store=ResearchInstanceStore(str(path),SOURCE)
    try:
        initial=snapshot();store.ingest(initial,expected_head=None)
        with sqlite3.connect(path) as db:
            try:
                db.execute("UPDATE t09_objects SET payload='{}' WHERE rowid=(SELECT MIN(rowid) FROM t09_objects)")
            except sqlite3.IntegrityError:
                return  # A database immutability constraint blocked the write.
        try:integrity=store.verify_integrity()
        except ValueError:return
        assert integrity is False
    finally:store.close()


def test_t09_audit_tampering_is_detected(copied):
    path=copied[1];store=ResearchInstanceStore(str(path),SOURCE)
    try:
        initial=snapshot();store.ingest(initial,expected_head=None)
        with sqlite3.connect(path) as db:
            try:db.execute("UPDATE audit_log SET actor='tampered' WHERE id=(SELECT MAX(id) FROM audit_log)")
            except sqlite3.IntegrityError:return
        try:integrity=store.verify_integrity()
        except ValueError:return
        assert integrity is False
    finally:store.close()

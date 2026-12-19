"""Explicit, experimental early RE capture for one normal multiplayer client."""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
import threading
import time
import uuid

import psutil

from .re_case_bundle import build_bundle, load_client, sha256, valid_client_id
from .re_start_gate import StartGate, capture_gate_binary
from .record_re_flight import record, RetainedHookOwner


class CaptureLaunch:
    def __init__(self, root, match_id, player_id, participants, on_bundle_ready=None):
        self.root = Path(root).resolve()
        if (not isinstance(match_id, str) or not 1 <= len(match_id) <= 128 or
                match_id != match_id.strip() or not valid_client_id(player_id) or
                type(participants) is not int or not 2 <= participants <= 8):
            raise ValueError('RE capture requires match, player and at least two humans')
        self.match_id = str(match_id)
        self.client_id = str(player_id)
        self.participants = participants
        self.on_bundle_ready = on_bundle_ready
        self.directory = self.root / 'doc' / 're-captures' / uuid.uuid4().hex
        self.capture = self.directory / 'capture'
        self.bundle = self.directory / (self.client_id + '.zip')
        self.gate_file = self.root / 'WawReCaptureGate.dll'
        self.gate = None
        self.game = None
        self.thread = None
        self._gate_hash = None
        self._installed_gate = False
        self._artifact_baseline = {}

    def launch(self, launch_fn):
        from .re_capture_artifacts import baseline
        self._artifact_baseline = baseline(self.root)
        self.directory.mkdir(parents=True, exist_ok=False)
        try:
            self.gate = StartGate()
            env = dict(os.environ, WAW_RE_GATE_TOKEN=self.gate.token)
            def prepare_gate():
                if self.gate_file.exists() or (self.root / 'WawReGate.dll').exists():
                    raise FileExistsError('Game directory already contains an RE startup gate')
                compiled = capture_gate_binary(self.root)
                self._gate_hash = hashlib.sha256(compiled.read_bytes()).hexdigest()
                self._installed_gate = True
                with compiled.open('rb') as source, self.gate_file.open('xb') as target:
                    shutil.copyfileobj(source, target)
            process = launch_fn(env, prepare_gate, self._remove_owned_gate)
        except BaseException as exc:
            if self.gate is not None:
                self.gate.close()
            self._remove_owned_gate()
            self._write_result({'match_id': self.match_id, 'client_id': self.client_id,
                                'participants': self.participants, 'status': 'launch-failed',
                                'error': str(exc)})
            raise
        self.thread = threading.Thread(target=self._capture, args=(process,),
                                       name='WAWRECapture', daemon=True)
        self.thread.start()
        return process

    def _find_game(self, process):
        parent = psutil.Process(process.pid)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            try:
                for child in parent.children(recursive=True):
                    if (child.name().lower() == 'gamemd.exe' and
                            Path(child.exe()).resolve() == self.root / 'gamemd.exe'):
                        return child
            except psutil.NoSuchProcess:
                break
            time.sleep(0.05)
        raise RuntimeError('Owned gamemd.exe did not appear before capture deadline')

    def _capture(self, process):
        hook_owner=RetainedHookOwner()
        outcome = {'match_id': self.match_id, 'client_id': self.client_id,
                   'participants': self.participants, 'status': 'starting'}
        try:
            self.game = self._find_game(process)
            self.gate.wait_ready()
            try:
                manifest = record(self.game.pid, self.match_id, self.client_id,
                                  self.participants, self.capture,
                                  expected_create_time=self.game.create_time(),
                                  retain_hooks_on_stop=True,retained_hook_owner=hook_owner,
                                  retention_seconds=300,
                                  on_ready=lambda: dict(kind='launcher-early-capture',
                                                        site='0x52ba60', **self.gate.release()))
            except Exception as exc:
                # A failed recorder can still have valuable, finalized evidence.
                # Preserve it as failed; never relabel it a complete capture.
                if not all((self.capture/name).is_file() for name in ('manifest.json','events.jsonl')):
                    raise
                logging.exception('[RE capture] preserving partial recording')
                manifest = json.loads((self.capture/'manifest.json').read_text(encoding='utf-8'))
                manifest.update(status='failed', error=str(exc))
                from .record_re_flight import save_manifest
                save_manifest(self.capture, manifest)
                outcome['error'] = str(exc)
                try:
                    self.gate.release()
                except Exception:
                    pass
            outcome['status'] = manifest['status']
            outcome['capture'] = str(self.capture)
            # The mismatch hook fires before SYNC/except finish writing.
            # Keep the persisted trace, and package only after target exit.
            while self.game.is_running():
                time.sleep(0.5)
            from .re_capture_artifacts import append_final
            append_final(self.root, self.capture, self._artifact_baseline)
            build_bundle([self.capture], self.bundle)
            outcome['bundle'] = str(self.bundle)
            if self.on_bundle_ready is not None:
                client = load_client(self.capture)
                metadata = {
                    'match_id': self.match_id,
                    'client_id': self.client_id,
                    'status': manifest['status'],
                    'capture': str(self.capture),
                    'directory_name': self.bundle.name,
                    'bytes': self.bundle.stat().st_size,
                    'bundle_sha256': sha256(self.bundle),
                    'manifest_sha256': client['manifest_sha256'],
                    'events_sha256': client['events_sha256'],
                }
                try:
                    notified = self.on_bundle_ready(self.bundle, metadata)
                    outcome['local_notification_sent'] = bool(notified)
                except BaseException as exc:
                    outcome['local_notification_error'] = str(exc)
                    logging.exception('[RE capture] local bundle notification failed')
        except BaseException as exc:
            outcome.update(status='failed', error=str(exc))
            logging.exception('[RE capture] failed match=%s client=%s', self.match_id, self.client_id)
            try:
                self.gate.release()
            except Exception:
                pass
        finally:
            try:
                self._write_result(outcome)
            finally:
                try:
                    if self.game is not None:
                        while self.game.is_running():
                            time.sleep(0.5)
                    else:
                        process.wait()
                finally:
                    try:
                        hook_owner.release_after_exit()
                    finally:
                        self.gate.close()
                        self._remove_owned_gate()

    def _write_result(self, result):
        (self.directory / 'result.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def _remove_owned_gate(self):
        if not self._installed_gate or not self.gate_file.is_file():
            return
        if (not self._gate_hash or
                hashlib.sha256(self.gate_file.read_bytes()).hexdigest() == self._gate_hash):
            try:
                self.gate_file.unlink()
            except OSError:
                logging.exception('[RE capture] could not remove owned gate %s', self.gate_file)

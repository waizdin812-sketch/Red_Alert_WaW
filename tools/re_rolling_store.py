"""Bounded on-disk history; rotation is explicit, never called lossless."""
import json
from collections import deque
from pathlib import Path
import shutil

INITIAL_KINDS = {'rng-init-before', 'rng-init-after', 'rng-copy-before', 'rng-copy-after',
                 'seed-write-before', 'seed-write-after', 'rng-state'}
SUMMARY_KINDS = {'crc', 'mismatch', 'probe-error', 'production-enter', 'production-leave',
                 'production-write-before', 'production-write-after', 'factory-lifetime',
                 'autoload-enter', 'autoload-exit', 'autoload-query', 'input-queue-check', 'input-queue-result',
                 'input-queue-transfer-before','input-queue-transfer-after'}

class SegmentLog:
    def __init__(self, directory, budget):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.budget = budget
        self.segment_limit = max(1, min(4*1024*1024, budget//8))
        self.parts = deque()
        self.stream = None
        self.total = self.rows = self.evicted = self.oversize = 0
        self.counter = 0
        self.published = None

    def append(self, row):
        raw = (json.dumps(row, ensure_ascii=False, separators=(',', ':'))+chr(10)).encode('utf-8')
        if len(raw) > self.budget:
            self.oversize += 1
            return
        if self.stream is None or self.parts[-1]['bytes']+len(raw)>self.segment_limit:
            if self.stream: self.stream.close()
            self.counter += 1
            path = self.directory / ('%08d.jsonl' % self.counter)
            self.stream = path.open('xb')
            self.parts.append(dict(path=path, bytes=0, rows=0, first_seq=row['seq'],
                first_frame=row.get('frame'), last_seq=row['seq'], last_frame=row.get('frame')))
        part = self.parts[-1]
        self.stream.write(raw)
        part.update(bytes=part['bytes']+len(raw), rows=part['rows']+1,
                    last_seq=row['seq'], last_frame=row.get('frame'))
        self.total += len(raw)
        self.rows += 1
        while self.total > self.budget and len(self.parts)>1:
            old = self.parts.popleft()
            old['path'].unlink()
            self.total -= old['bytes']
            self.rows -= old['rows']
            self.evicted += old['rows']

    def flush(self):
        if self.stream: self.stream.flush()

    def metadata(self):
        return dict(bytes=self.total, rows=self.rows, evicted_rows=self.evicted, oversized_rows=self.oversize,
            first_seq=self.parts[0]['first_seq'] if self.parts else None,
            last_seq=self.parts[-1]['last_seq'] if self.parts else None,
            first_frame=self.parts[0]['first_frame'] if self.parts else None,
            last_frame=self.parts[-1]['last_frame'] if self.parts else None,
            published_file=self.published,
            segments=[] if self.published else [str(p['path'].relative_to(self.directory.parent)) for p in self.parts])

    def publish(self, destination):
        if self.stream: self.stream.close(); self.stream = None
        # Keep recoverable source segments until atomic publication succeeds.
        tmp = Path(destination).with_suffix('.tmp')
        with tmp.open('wb') as target:
            for part in self.parts:
                with part['path'].open('rb') as source: shutil.copyfileobj(source, target, 1024*1024)
        tmp.replace(destination)
        self.published = Path(destination).name
        for part in self.parts: part['path'].unlink()
        self.directory.rmdir()

class RollingCapture:
    def __init__(self, output, max_bytes):
        if type(max_bytes) is not int or max_bytes < 4096:
            raise ValueError('RE rolling budget must be at least 4096 bytes')
        self.output = Path(output)
        self.max_bytes = max_bytes
        self.initial_limit = min(4*1024*1024, max_bytes//16)
        summary_budget = max_bytes//8
        self.detail = SegmentLog(self.output/'detail-segments', max_bytes-self.initial_limit-summary_budget)
        self.summary = SegmentLog(self.output/'summary-segments', summary_budget)
        self.initial = (self.output/'initialization.jsonl').open('xb')
        self.initial_bytes = self.initial_omitted = self.observed = 0

    def append(self, row):
        self.observed += 1
        self.detail.append(row)
        if row.get('kind') in INITIAL_KINDS:
            raw=(json.dumps(row, separators=(',', ':'))+chr(10)).encode('utf-8')
            if self.initial_bytes+len(raw)<=self.initial_limit:
                self.initial.write(raw); self.initial_bytes += len(raw)
            else: self.initial_omitted += 1
        if row.get('kind') in SUMMARY_KINDS:
            compact={k:row[k] for k in ('seq','kind','frame','crc','name','event_seq',
                'call_seq','local_crc','remote_crc','source_frame','sender','error',
                'queue_count','accepted_by_capacity','return_value','queue_check_seq',
                'queue_count_before','queue_count_after','queue_count_delta',
                'queue_tail_before','queue_tail_after','queue_delta_indicates_enqueue','observation_point',
                'before_seq','queue_head','destination_tail','destination_count','scheduled_delay','scheduled_frame','scheduled_house') if k in row}
            self.summary.append(compact)

    def flush(self):
        self.detail.flush(); self.summary.flush(); self.initial.flush()

    def metadata(self):
        return dict(mode='rolling-segments', budget_bytes=self.max_bytes, observed_rows=self.observed,
            detail=self.detail.metadata(), summary=self.summary.metadata(),
            initialization_bytes=self.initial_bytes, initialization_omitted=self.initial_omitted,
            scope='Bounded recent detail plus longer summaries and capped initialization; not full history')

    def __enter__(self): return self

    def __exit__(self, *args):
        self.flush(); self.initial.close()
        self.detail.publish(self.output/'events.jsonl')
        self.summary.publish(self.output/'summary.jsonl')

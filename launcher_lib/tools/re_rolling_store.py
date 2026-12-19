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
    def __init__(self, directory, budget, retention_seconds=None):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.budget = budget
        self.retention_seconds = retention_seconds
        self.cutoff_ms = None
        self.segment_limit = max(1, min(4*1024*1024, budget//8) if budget is not None else 4*1024*1024)
        self.parts = deque()
        self.stream = None
        self.total = self.rows = self.evicted = self.oversize = 0
        self.counter = 0
        self.published = None

    def append(self, row):
        raw = (json.dumps(row, ensure_ascii=False, separators=(',', ':'))+chr(10)).encode('utf-8')
        if self.budget is not None and len(raw) > self.budget:
            self.oversize += 1
            return
        if (self.stream is None or self.parts[-1]['bytes']+len(raw)>self.segment_limit or
                (self.retention_seconds is not None and
                 row['capture_time_ms']-self.parts[-1]['first_time_ms'] >= 1000)):
            if self.stream: self.stream.close()
            self.counter += 1
            path = self.directory / ('%08d.jsonl' % self.counter)
            self.stream = path.open('xb')
            self.parts.append(dict(path=path, bytes=0, rows=0, first_seq=row['seq'],
                first_frame=row.get('frame'), last_seq=row['seq'], last_frame=row.get('frame'), last_time_ms=None, first_time_ms=row.get('capture_time_ms')))
        part = self.parts[-1]
        self.stream.write(raw)
        part.update(bytes=part['bytes']+len(raw), rows=part['rows']+1,
                    last_seq=row['seq'], last_frame=row.get('frame'))
        self.total += len(raw)
        self.rows += 1
        if self.retention_seconds is not None:
            stamp = row['capture_time_ms']
            part['last_time_ms'] = stamp
            self.cutoff_ms = stamp - self.retention_seconds*1000
        while len(self.parts)>1 and ((self.budget is not None and self.total > self.budget) or
                (self.cutoff_ms is not None and self.parts[0]['last_time_ms'] < self.cutoff_ms)):
            old = self.parts.popleft()
            old['path'].unlink()
            self.total -= old['bytes']
            self.rows -= old['rows']
            self.evicted += old['rows']

    def flush(self):
        if self.stream: self.stream.flush()

    def metadata(self):
        return dict(bytes=self.total, rows=self.rows, evicted_rows=self.evicted, oversized_rows=self.oversize,
            first_seq=(self._published_first['seq'] if hasattr(self, '_published_first') else
                       self.parts[0]['first_seq'] if self.parts else None),
            last_seq=self.parts[-1]['last_seq'] if self.parts else None,
            first_frame=(self._published_first.get('frame') if hasattr(self, '_published_first') else
                         self.parts[0]['first_frame'] if self.parts else None),
            last_frame=self.parts[-1]['last_frame'] if self.parts else None,
            published_file=self.published,
            segments=[] if self.published else [str(p['path'].relative_to(self.directory.parent)) for p in self.parts])

    def publish(self, destination):
        if self.stream: self.stream.close(); self.stream = None
        # Keep recoverable source segments until atomic publication succeeds.
        tmp = Path(destination).with_suffix('.tmp')
        with tmp.open('wb') as target:
            for part in self.parts:
                with part['path'].open('rb') as source:
                    if self.cutoff_ms is None:
                        shutil.copyfileobj(source, target, 1024*1024)
                    else:
                        for line in source:
                            row = json.loads(line)
                            if row['capture_time_ms'] >= self.cutoff_ms:
                                if not hasattr(self, '_published_first'):
                                    self._published_first = row
                                target.write(line)
                            else:
                                self.evicted += 1
                                self.rows -= 1
                                self.total -= len(line)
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


class TimeWindowCapture(RollingCapture):
    """Keep recent detail by elapsed capture time, without a byte eviction cap."""
    def __init__(self, output, retention_seconds=300):
        self.output = Path(output)
        self.retention_seconds = retention_seconds
        self.max_bytes = None
        self.initial_limit = 4*1024*1024
        self.detail = SegmentLog(self.output/'detail-segments', None, retention_seconds)
        self.summary = SegmentLog(self.output/'summary-segments', 32*1024*1024)
        self.initial = (self.output/'initialization.jsonl').open('xb')
        self.initial_bytes = self.initial_omitted = self.observed = 0

    def metadata(self):
        result = super().metadata()
        result.update(mode='rolling-time-window', retention_seconds=self.retention_seconds,
                      scope='Recent elapsed-time detail, bounded summaries and initialization')
        return result

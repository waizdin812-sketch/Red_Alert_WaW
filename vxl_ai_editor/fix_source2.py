from pathlib import Path
p=Path('vxl_ai_editor/app.py')
s=p.read_text(encoding='utf-8')
a=s.index('    def parse_line(self, line):')
b=s.index('    def handle_process_finished',a)
r='''    def parse_line(self, line):
        if not line:
            return
        try:
            obj = json.loads(line)
        except Exception:
            self.event.emit({"kind": "status", "text": line})
            return
        typ = obj.get("type", "")
        item = obj.get("item") or {}
        itype = item.get("type", "")
        if typ == "thread.started":
            self.event.emit({"kind": "status", "text": "Codex session started"})
        elif typ == "turn.started":
            self.event.emit({"kind": "thinking", "text": "Analyzing task..."})
        elif typ == "item.started":
            if itype in ("command_execution", "shell"):
                self.event.emit({"kind": "action", "text": "Executing a command"})
            elif itype == "file_change":
                self.event.emit({"kind": "action", "text": "Updating files"})
        elif typ == "item.updated":
            if itype in ("reasoning", "analysis"):
                summary = item.get("text") or item.get("summary") or "Analyzing the approach..."
                self.event.emit({"kind": "thinking", "text": str(summary)})
            elif itype in ("command_execution", "shell"):
                self.event.emit({"kind": "command", "text": item.get("command") or "Command running..."})
        elif typ == "item.completed":
            if itype in ("agent_message", "assistant_message"):
                self.event.emit({"kind": "answer", "text": item.get("text", "")})
            elif itype == "file_change":
                for change in item.get("changes", []):
                    self.event.emit({"kind": "file", "text": change.get("path", "") + " | " + change.get("kind", "")})
            elif itype in ("command_execution", "shell"):
                output = item.get("aggregated_output", "")
                if output:
                    self.event.emit({"kind": "detail", "text": output[-6000:]})
        elif typ == "turn.completed":
            self.event.emit({"kind": "status", "text": "Turn completed"})
        elif typ == "turn.failed":
            self.event.emit({"kind": "error", "text": json.dumps(obj.get("error", obj), ensure_ascii=False)})
        elif typ == "error":
            self.event.emit({"kind": "error", "text": obj.get("message", str(obj))})

'''
s=s[:a]+r+s[b:]
# replace broken callback method marker block via reliable ASCII replacement
needle='    def done(self, code):'
idx=s.index(needle,s.index('class Window'))
s=s[:idx]+'    def on_codex_finished(self, code):\n        self.done(code)\n\n'+s[idx:]
p.write_text(s,encoding='utf-8')

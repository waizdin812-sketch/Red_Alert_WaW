from pathlib import Path
p=Path('vxl_ai_editor/app.py')
s=p.read_text(encoding='utf-8')
a=s.index('    def start(self):',s.index('class CodexProcess'))
b=s.index('    def read_output(self):',a)
replacement='''    def start(self):
        args = ["/d", "/c", CODEX, "exec", "--json", "--cd", self.cwd,
                "--dangerously-bypass-approvals-and-sandbox", "--skip-git-repo-check", "-"]
        self.event.emit({"kind": "status", "text": "Codex is starting..."})
        self.proc.start("cmd.exe", args)

    def handle_process_error(self, error):
        if error == QtCore.QProcess.FailedToStart:
            msg = "Codex failed to start: " + self.proc.errorString()
            self.event.emit({"kind": "error", "text": msg})
            log_error(msg)
            self.completed.emit(-1)

'''
s=s[:a]+replacement+s[b:]
# restore accidental literal backslash-newline insertion in slot block
s=s.replace('    @QtCore.pyqtSlot(int)\\n    def on_codex_finished(self, code):\\n        self.done(code)\\n\\n    def done(self, code):','    def on_codex_finished(self, code):\n        self.done(code)\n\n    def done(self, code):')
p.write_text(s,encoding='utf-8')

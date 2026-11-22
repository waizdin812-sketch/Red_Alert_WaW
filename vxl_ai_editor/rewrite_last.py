from pathlib import Path
p=Path('vxl_ai_editor/app.py');s=p.read_text(encoding='utf-8')
a=s.index('    def start(self):',s.index('class Window'))
b=s.index('    def closeEvent',a)
r='''    def start(self):
        text=self.prompt.toPlainText().strip()
        if not text:
            self.add_event("error", "\\u8bf7\\u5148\\u5199\\u4e0b\\u4efb\\u52a1\\u63cf\\u8ff0\\u3002"); return
        if not CONFIG_FILE.exists():
            self.add_event("error", "\\u627e\\u4e0d\\u5230\\u914d\\u7f6e\\u6587\\u4ef6\\uff1a"+str(CONFIG_FILE)); return
        if not SKILL.exists():
            self.add_event("error", "\\u627e\\u4e0d\\u5230\\u5185\\u7f6e skill\\uff1a"+str(SKILL)); return
        cwd=str(Path(self.cwd.text()).expanduser().resolve())
        prompt=("You are using VXL AI Studio. Read and follow the bundled skill at: "+str(SKILL)+". Perform the requested task. Provide brief progress updates in Chinese. At completion, list absolute paths for the output VXL, eight-direction images, comparison image, and report.json.\\n\\nUser task:\\n"+text)
        self.add_event("status", "\\u4efb\\u52a1\\u5df2\\u63d0\\u4ea4 \\u00b7 \\u5de5\\u4f5c\\u76ee\\u5f55\\uff1a"+cwd)
        self.set_badge("running"); self.run_button.setEnabled(False); self.stop_button.setEnabled(True)
        try:
            self.proc=CodexProcess(prompt,cwd,self)
            self.proc.event.connect(lambda event:self.add_event(event.get("kind","status"),event.get("text","")))
            self.proc.completed.connect(self.on_codex_finished)
            self.proc.proc.started.connect(self.proc.send_prompt)
            self.proc.start()
        except Exception as exc:
            log_error(traceback.format_exc()); self.add_event("error",str(exc)); self.on_codex_finished(-1)

    def on_codex_finished(self, code):
        self.set_badge("done" if code==0 else "error")
        self.add_event("status", "Codex exit code: "+str(code))
        self.run_button.setEnabled(True); self.stop_button.setEnabled(False); self.proc=None

    def stop(self):
        if self.proc:
            self.proc.stop(); self.add_event("status", "Stop requested")

'''
s=s[:a]+r+s[b:]
a=s.index('def excepthook(')
b=s.index('\n\nif __name__',a)
s=s[:a]+'''def excepthook(exc_type, exc_value, exc_tb):
    detail="".join(traceback.format_exception(exc_type,exc_value,exc_tb)); log_error(detail)
    try:
        QtWidgets.QMessageBox.critical(None,"VXL AI Studio Error","An unexpected error occurred. Log: LocalAppData\\\\VXL_AI_Editor\\\\crash.log\\n\\n"+str(exc_value))
    except Exception:
        pass
'''+s[b:]
p.write_text(s,encoding='utf-8')

"""Owned Windows named-event handshake for diagnostic early capture."""
import ctypes
from ctypes import wintypes
import hashlib
from pathlib import Path
import subprocess
import uuid

CAPTURE_GATE_SHA256 = '472faded7f69db281bb09c563a8e23ca5f518f128804a801a3924e7a73521ef4'


class StartGate:
    def __init__(self):
        self.token=uuid.uuid4().hex
        self.api=ctypes.WinDLL('kernel32',use_last_error=True)
        self.api.CreateEventW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.BOOL,wintypes.LPCWSTR]
        self.api.CreateEventW.restype=wintypes.HANDLE
        self.api.SetEvent.argtypes=[wintypes.HANDLE];self.api.SetEvent.restype=wintypes.BOOL
        self.api.CloseHandle.argtypes=[wintypes.HANDLE];self.api.CloseHandle.restype=wintypes.BOOL
        self.api.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        self.api.WaitForSingleObject.restype=wintypes.DWORD
        self.handles=[]
        try:
            for kind in ('Ready','Release','Accepted','Expired'):
                handle=self.api.CreateEventW(None,True,False,'Local\\WawRe'+kind+'_'+self.token)
                if not handle: raise ctypes.WinError(ctypes.get_last_error())
                self.handles.append(handle)
        except Exception:
            self.close();raise

    def wait_ready(self,seconds=15):
        status=self.api.WaitForSingleObject(self.handles[0],int(seconds*1000))
        if status!=0: raise RuntimeError('Initialization gate did not become ready: '+hex(status))

    def release(self,seconds=5):
        if self.api.WaitForSingleObject(self.handles[3],0)==0:
            raise RuntimeError('Initialization gate expired before recorder release')
        if not self.api.SetEvent(self.handles[1]): raise ctypes.WinError(ctypes.get_last_error())
        status=self.api.WaitForSingleObject(self.handles[2],int(seconds*1000))
        if status!=0:
            expired=self.api.WaitForSingleObject(self.handles[3],0)==0
            raise RuntimeError('Initialization gate release was not acknowledged; expired='+str(expired))
        return {'release_acknowledged':True,'timeout_observed':False}

    def close(self):
        for handle in self.handles: self.api.CloseHandle(handle)
        self.handles=[]


def build_gate(directory, *, capture_only=False, output_directory=None):
    # Fixed Syringe declarations are only valid for the audited EXE359.
    if __package__: from .audit_sync_binary import audit
    else: from audit_sync_binary import audit
    import pefile
    audit(directory/'gamemd.exe')
    image=pefile.PE(str(directory/'gamemd.exe'))
    try:
        sites = [(0x52BA60,'b8302f0000')]
        if not capture_only:
            sites.append((0x6BBE56,'68140f8400'))
        for address,expected in sites:
            actual=image.get_data(address-image.OPTIONAL_HEADER.ImageBase,5).hex()
            if actual!=expected: raise ValueError('Startup gate bytes differ at '+hex(address))
    finally:
        image.close()
    source=Path(__file__).with_suffix('.cpp').resolve()
    output_directory=(Path(output_directory) if output_directory is not None else Path(directory)).resolve()
    output_directory.mkdir(parents=True,exist_ok=True)
    batch=output_directory/'build-re-gate.cmd'
    name='WawReCaptureGate.dll' if capture_only else 'WawReGate.dll'
    define='/DWAW_RE_CAPTURE_ONLY ' if capture_only else ''
    batch.write_text('@echo off\ncall "D:/Programs/VisualStudio/VS2022/VC/Auxiliary/Build/vcvars32.bat" >nul\n'
        'if errorlevel 1 exit /b 1\ncl /nologo /LD /MT /O2 '+define+'"'+str(source)+'" /Fe:'+name+' /link /MACHINE:X86\n',encoding='utf-8')
    completed=subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=output_directory,capture_output=True,text=True)
    if completed.returncode: raise RuntimeError(completed.stdout+completed.stderr)
    return output_directory/name


def capture_gate_binary(directory):
    """Return the audited, packaged single-instance gate for EXE359."""
    from .audit_sync_binary import audit
    import pefile

    exe=Path(directory)/'gamemd.exe'
    audit(exe)
    image=pefile.PE(str(exe))
    try:
        actual=image.get_data(0x52BA60-image.OPTIONAL_HEADER.ImageBase,5).hex()
        if actual!='b8302f0000':
            raise ValueError('EXE359 startup gate instruction differs')
    finally:
        image.close()
    binary=Path(__file__).resolve().parents[1]/'launcher_lib'/'native'/'bin'/'WawReCaptureGate.dll'
    if not binary.is_file() or hashlib.sha256(binary.read_bytes()).hexdigest()!=CAPTURE_GATE_SHA256:
        raise ValueError('Bundled RE capture gate missing or hash mismatch')
    return binary

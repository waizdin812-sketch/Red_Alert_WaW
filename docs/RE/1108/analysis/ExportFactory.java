import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class ExportFactory extends GhidraScript {
  public void run() throws Exception {
    String[] args = getScriptArgs();
    PrintWriter out = new PrintWriter(new OutputStreamWriter(new FileOutputStream(args[0]), StandardCharsets.UTF_8));
    out.println("PROGRAM="+currentProgram.getName()+" SHA256="+currentProgram.getExecutableSHA256()+" BASE="+currentProgram.getImageBase());
    long[] sites = {0x4c9c70L,0x4c9ff0L,0x4ca1a0L,0x4ca430L,0x4ca5a0L,0x4ca620L,0x4fa350L,0x4faa10L,0x4fb0e0L,0x6aad00L,0x4c6cb0L,0x64cc68L,0x64dea0L,0xb9ee30L,0xb9ee80L,0xb9eeb0L,0xc4b000L};
    DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
    Set<String> seen = new HashSet<String>();
    for(long site: sites) {
      Address a=toAddr(site); Function f=getFunctionAt(a);
      if(f==null) f=getFunctionContaining(a);
      if(f==null) { disassemble(a); f=createFunction(a,null); }
      out.println("\nSITE="+a+" FUNCTION="+(f==null?"UNKNOWN":f.getName()+" "+f.getEntryPoint()+" BODY="+f.getBody()));
      for(Reference r:getReferencesTo(a)) out.println("XREF "+r.getFromAddress()+" "+r.getReferenceType());
      if(f==null || !seen.add(f.getEntryPoint().toString())) continue;
      DecompileResults result=d.decompileFunction(f,90,monitor);
      out.println(result.getDecompiledFunction()==null?"DECOMPILE_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());
      if(site!=0x64dea0L && site!=0x4c6cb0L) {
        InstructionIterator it=currentProgram.getListing().getInstructions(f.getBody(),true);
        while(it.hasNext()) {Instruction i=it.next();out.println(i.getAddress()+" "+i);}
      }
      out.flush();
    }
    long[] anchors={0x4ca458L,0x64ffc9L,0x4ca430L,0x4fa350L,0x4c711bL,0x4c6970L,0xba56c2L,0x6aad00L};
    for(long site:anchors) {out.println("\nANCHOR="+Long.toHexString(site));for(Reference r:getReferencesTo(toAddr(site))) out.println("XREF "+r.getFromAddress()+" "+r.getReferenceType()+" OWNER="+getFunctionContaining(r.getFromAddress()));}
    d.dispose();out.close();println("FACTORY_EXPORT_COMPLETE "+args[0]);
  }
}


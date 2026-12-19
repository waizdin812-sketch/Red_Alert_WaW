import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;

/** Read-only export from the existing 359 analysis database. */
public class TraceRngInitialization extends ghidra.app.script.GhidraScript {
  public void run() throws Exception {
    String expected="0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba";
    if (!expected.equalsIgnoreCase(currentProgram.getExecutableSHA256()))
      throw new IllegalStateException("Analysis database target fingerprint differs");
    String[] args=getScriptArgs();
    if(args.length!=1) throw new IllegalArgumentException("Supply output path");
    DecompInterface decomp=new DecompInterface();
    decomp.openProgram(currentProgram);
    try(PrintWriter out=new PrintWriter(args[0],StandardCharsets.UTF_8)) {
      out.println("STATIC GHIDRA DATABASE EVIDENCE; no target executed; inferred references may be incomplete.");
      out.println("PROGRAM="+currentProgram.getName()+" SHA256="+currentProgram.getExecutableSHA256());
      LinkedHashSet<Function> functions=new LinkedHashSet<>();
      for(long target:new long[]{0x65C6D0L,0xA8B230L,0xA8ED94L}) {
        Address address=toAddr(target);
        out.println("TARGET="+address);
        ReferenceIterator refs=currentProgram.getReferenceManager().getReferencesTo(address);
        while(refs.hasNext()) {
          Reference ref=refs.next();
          if(target!=0x65C6D0L && !ref.getReferenceType().isWrite()) continue;
          Function fn=getFunctionContaining(ref.getFromAddress());
          Instruction ins=getInstructionAt(ref.getFromAddress());
          out.println("XREF="+ref.getFromAddress()+" TYPE="+ref.getReferenceType()+
              " FUNCTION="+(fn==null?"unknown":fn.getEntryPoint())+" INSN="+ins);
          if(fn!=null) functions.add(fn);
        }
      }
      Function ctor=getFunctionAt(toAddr(0x6832C0L));
      if(ctor!=null) functions.add(ctor);
      for(Function fn:functions) {
        monitor.checkCancelled();
        out.println("\nFUNCTION="+fn.getEntryPoint()+" NAME="+fn.getName());
        DecompileResults result=decomp.decompileFunction(fn,60,monitor);
        out.println(result.getDecompiledFunction()==null?"DECOMP_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());
      }
      out.println("EXPORT_COMPLETE functions="+functions.size());
    } finally { decomp.dispose(); }
  }
}

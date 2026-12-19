import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;

/** Read-only candidate export; labels from YRpp/Ares are hypotheses, not runtime facts. */
public class TraceAirfieldDamage extends ghidra.app.script.GhidraScript {
  public void run() throws Exception {
    String expected="0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba";
    if(!expected.equalsIgnoreCase(currentProgram.getExecutableSHA256()))
      throw new IllegalStateException("Analysis database fingerprint differs");
    String[] args=getScriptArgs();
    if(args.length<1) throw new IllegalArgumentException("Supply output path and optional hexadecimal entry addresses");
    DecompInterface decomp=new DecompInterface();
    decomp.openProgram(currentProgram);
    try(PrintWriter out=new PrintWriter(args[0],StandardCharsets.UTF_8)) {
      out.println("STATIC CANDIDATE EVIDENCE; database analysis; no game executed.");
      out.println("SHA256="+currentProgram.getExecutableSHA256());
      LinkedHashSet<Function> functions=new LinkedHashSet<>();
      long[] seeds=new long[]{0x4423E7L,0x41668BL,0x44C844L,0x441F60L,0x65AD50L,0x65AD90L,0x65AE60L};
      if(args.length>1) {
        seeds=new long[args.length-1];
        for(int i=1;i<args.length;i++) seeds[i-1]=Long.decode(args[i]);
      }
      for(long seed:seeds) {
        Address a=toAddr(seed); Function f=getFunctionContaining(a);
        out.println("SEED="+a+" FUNCTION="+(f==null?"UNRESOLVED":f.getEntryPoint()));
        for(Reference ref:getReferencesTo(a))
          out.println("INCOMING "+ref.getFromAddress()+" -> "+ref.getToAddress()+" "+ref.getReferenceType());
        if(f!=null) functions.add(f);
      }
      int instructionCount=0;
      for(Function f:functions) {
        monitor.checkCancelled();
        out.println("\nFUNCTION="+f.getEntryPoint()+" BODY="+f.getBody());
        DecompileResults result=decomp.decompileFunction(f,60,monitor);
        out.println(result.getDecompiledFunction()==null?"DECOMP_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());
        InstructionIterator it=currentProgram.getListing().getInstructions(f.getBody(),true);
        while(it.hasNext()) {
          Instruction ins=it.next(); StringBuilder hex=new StringBuilder();
          for(byte b:ins.getBytes()) hex.append(String.format("%02x",b&255));
          out.println("INSN "+ins.getAddress()+" "+hex+" "+ins);
          instructionCount++;
          for(Reference ref:ins.getReferencesFrom())
            if(ref.getReferenceType().isFlow())
              out.println("FLOW "+ref.getFromAddress()+" -> "+ref.getToAddress()+" "+ref.getReferenceType());
        }
      }
      out.println("EXPORT_COMPLETE functions="+functions.size()+" instructions="+instructionCount);
    } finally {decomp.dispose();}
  }
}

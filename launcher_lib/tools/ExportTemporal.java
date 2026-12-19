import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
public class ExportTemporal extends ghidra.app.script.GhidraScript {
 public void run() throws Exception {
  println("TARGET_SHA256="+currentProgram.getExecutableSHA256());
  DecompInterface d=new DecompInterface(); d.openProgram(currentProgram);
  for(long site:new long[]{0x71AF20L,0x71A760L,0x71AE50L,0x71AD40L}) {
   Address a=toAddr(site); Function f=getFunctionAt(a);
   println("SITE="+a+" FUNCTION="+(f==null?"unknown":f.getName()));
   for(Reference r:getReferencesTo(a)) println("XREF="+r.getFromAddress()+" TYPE="+r.getReferenceType());
   if(f!=null){DecompileResults result=d.decompileFunction(f,45,monitor);
    println(result.getDecompiledFunction()==null?"DECOMP_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());}
  }
  d.dispose();println("TEMPORAL_EXPORT_COMPLETE");
 }
}

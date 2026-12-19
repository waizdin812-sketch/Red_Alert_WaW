import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
public class ExportReload extends ghidra.app.script.GhidraScript {
 public void run() throws Exception {
  println("TARGET_SHA256="+currentProgram.getExecutableSHA256());
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  for(long site:new long[]{0x6FB010L,0x6FB080L,0x51B350L,0x5206B0L}){
   Address a=toAddr(site);Function f=getFunctionAt(a);
   println("SITE="+a+" FUNCTION="+(f==null?"unknown":f.getName()));
   for(Reference r:getReferencesTo(a)){Function caller=getFunctionContaining(r.getFromAddress());println("XREF="+r.getFromAddress()+" TYPE="+r.getReferenceType()+" OWNER="+(caller==null?"unknown":caller.getEntryPoint()));}
   if(f!=null){DecompileResults result=d.decompileFunction(f,45,monitor);println(result.getDecompiledFunction()==null?"DECOMP_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());}
  }
  d.dispose();println("RELOAD_EXPORT_COMPLETE");
 }
}

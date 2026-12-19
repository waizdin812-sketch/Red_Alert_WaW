import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
public class ExportDeferredObjectCleanup extends ghidra.app.script.GhidraScript {
 public void run() throws Exception {
  println("TARGET_SHA256="+currentProgram.getExecutableSHA256());
  for(long site:new long[]{0xB0F698L,0xB0F69CL,0xB0F6A8L}){
   Address a=toAddr(site);println("SITE="+a);
   for(Reference r:getReferencesTo(a)){
    Function f=getFunctionContaining(r.getFromAddress());
    println("XREF="+r.getFromAddress()+" TYPE="+r.getReferenceType()+" OWNER="+(f==null?"unknown":f.getEntryPoint()));
   }
  }
  println("DEFERRED_CLEANUP_EXPORT_COMPLETE");
 }
}

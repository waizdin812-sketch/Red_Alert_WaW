import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
public class ExportGattlingScheduler extends ghidra.app.script.GhidraScript {
 public void run() throws Exception {
  println("TARGET_SHA256="+currentProgram.getExecutableSHA256());
  for(long site:new long[]{0x70DE70L,0x70E000L}){
   Address a=toAddr(site);println("SITE="+a);
   for(Reference r:getReferencesTo(a)){
    Function f=getFunctionContaining(r.getFromAddress());
    println("XREF="+r.getFromAddress()+" TYPE="+r.getReferenceType()+" OWNER="+(f==null?"unknown":f.getEntryPoint()));
   }
  }
  println("GATTLING_SCHEDULER_EXPORT_COMPLETE");
 }
}

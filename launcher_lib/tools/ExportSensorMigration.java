import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
public class ExportSensorMigration extends ghidra.app.script.GhidraScript {
 public void run() throws Exception {
  println("TARGET_SHA256="+currentProgram.getExecutableSHA256());
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  for(long site:new long[]{0x51A9FCL,0x54C19AL,0x4D85D0L}){
   Function f=getFunctionContaining(toAddr(site));
   println("SITE="+toAddr(site)+" FUNCTION="+(f==null?"unknown":f.getEntryPoint()));
   if(f!=null){for(Reference r:getReferencesTo(f.getEntryPoint()))println("XREF="+r.getFromAddress()+" TYPE="+r.getReferenceType());
    DecompileResults result=d.decompileFunction(f,45,monitor);println(result.getDecompiledFunction()==null?"DECOMP_FAIL "+result.getErrorMessage():result.getDecompiledFunction().getC());}
  }
  d.dispose();println("MIGRATION_EXPORT_COMPLETE");
 }
}

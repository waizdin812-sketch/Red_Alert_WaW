import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** Candidate MOV destinations only; shared offset does not establish object type. */
public class FindAssociationWriters extends ghidra.app.script.GhidraScript {
  public void run() throws Exception {
    String sha="0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba";
    if(!sha.equalsIgnoreCase(currentProgram.getExecutableSHA256())) throw new IllegalStateException("Wrong database");
    String[] args=getScriptArgs();
    if(args.length!=1 || Files.exists(Path.of(args[0]))) throw new IllegalArgumentException("New output required");
    try(PrintWriter out=new PrintWriter(args[0],StandardCharsets.UTF_8)) {
      out.println("STATIC DATABASE MOV DESTINATION CANDIDATES; not exhaustive writers, reachability or object type proof");
      out.println("SHA256="+sha);
      InstructionIterator it=currentProgram.getListing().getInstructions(true);
      int count=0;
      while(it.hasNext()) {
        monitor.checkCancelled();
        Instruction ins=it.next();
        if(!ins.getMnemonicString().equalsIgnoreCase("MOV") || ins.getNumOperands()<2) continue;
        String dest=ins.getDefaultOperandRepresentation(0).toLowerCase();
        if(!dest.matches(".*\\b0x11c\\b.*") || !dest.contains("[")) continue;
        Function f=getFunctionContaining(ins.getAddress());
        StringBuilder hex=new StringBuilder();
        for(byte b:ins.getBytes()) hex.append(String.format("%02x",b&255));
        out.println("CANDIDATE "+ins.getAddress()+" FUNCTION="+(f==null?"UNRESOLVED":f.getEntryPoint()));
        out.println("INSN "+ins.getAddress()+" "+hex+" "+ins);
        count++;
      }
      out.println("EXPORT_COMPLETE candidates="+count);
    }
  }
}

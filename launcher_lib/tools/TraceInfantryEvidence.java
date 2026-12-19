import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.framework.Application;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.LinkedHashSet;

/** Export existing database observations without redefining functions or editing bytes. */
public class TraceInfantryEvidence extends ghidra.app.script.GhidraScript {
  public void run() throws Exception {
    String expected = "0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba";
    if (!expected.equalsIgnoreCase(currentProgram.getExecutableSHA256()))
      throw new IllegalStateException("Analysis database fingerprint differs");
    String[] args = getScriptArgs();
    if (args.length < 2)
      throw new IllegalArgumentException("Supply NEW output path followed by explicit VA seeds");
    DecompInterface decomp = new DecompInterface();
    if (!decomp.openProgram(currentProgram))
      throw new IllegalStateException("Cannot open decompiler: " + decomp.getLastMessage());
    try (PrintWriter out = new PrintWriter(Files.newBufferedWriter(
        Path.of(args[0]), StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW))) {
      out.println("STATIC DATABASE OBSERVATIONS; no executable write or runtime execution.");
      out.println("SHA256=" + currentProgram.getExecutableSHA256());
      out.println("IMAGE_BASE=" + currentProgram.getImageBase());
      out.println("GHIDRA_VERSION=" + Application.getApplicationVersion());
      out.println("DATABASE_PATH=" + currentProgram.getDomainFile().getPathname());
      out.println("NOTE=Existing database may contain earlier manual function definitions.");
      out.println("NOTE=Function bodies may be fragmented by extension jumps; bounds are not semantic completeness.");
      LinkedHashSet<Function> functions = new LinkedHashSet<>();
      for (int n = 1; n < args.length; n++) {
        Address seed = toAddr(Long.decode(args[n]));
        Function function = getFunctionContaining(seed);
        out.println("SEED=" + seed + " FUNCTION=" + (function == null ? "UNRESOLVED" : function.getEntryPoint()));
        for (Reference ref : getReferencesTo(seed))
          out.println("INCOMING " + ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
        if (function != null) functions.add(function);
      }
      int instructionCount = 0;
      for (Function function : functions) {
        monitor.checkCancelled();
        out.println("\nFUNCTION=" + function.getEntryPoint() + " BODY=" + function.getBody());
        out.println("NAME=" + function.getName() + " SYMBOL_SOURCE=" + function.getSymbol().getSource() +
                    " NO_RETURN=" + function.hasNoReturn() + " THUNK=" + function.isThunk());
        DecompileResults result = decomp.decompileFunction(function, 60, monitor);
        out.println("DECOMPILER_MESSAGE=" + result.getErrorMessage());
        out.println("PSEUDOCODE_BEGIN");
        out.println(result.getDecompiledFunction() == null ? "UNAVAILABLE" : result.getDecompiledFunction().getC());
        out.println("PSEUDOCODE_END");
        InstructionIterator it = currentProgram.getListing().getInstructions(function.getBody(), true);
        while (it.hasNext()) {
          Instruction instruction = it.next();
          StringBuilder hex = new StringBuilder();
          for (byte value : instruction.getBytes()) hex.append(String.format("%02x", value & 255));
          out.println("INSN " + instruction.getAddress() + " " + hex + " " + instruction);
          instructionCount++;
          for (Reference ref : instruction.getReferencesFrom())
            if (ref.getReferenceType().isFlow())
              out.println("FLOW " + ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
        }
      }
      out.println("EXPORT_COMPLETE functions=" + functions.size() + " instructions=" + instructionCount);
      if (out.checkError()) throw new IllegalStateException("Output write failed");
      println("Exported " + functions.size() + " functions / " + instructionCount + " instruction records to " + args[0]);
    } finally {
      decomp.dispose();
    }
  }
}

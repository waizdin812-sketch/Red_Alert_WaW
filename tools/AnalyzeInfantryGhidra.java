import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import ghidra.util.task.ConsoleTaskMonitor;

public class AnalyzeInfantryGhidra extends ghidra.app.script.GhidraScript {
  private static final long[] TARGETS = {
    0x0051BD52L, 0x0051DF60L, 0x005200B0L, 0x005206B0L,
    0x006FDD50L, 0x00701120L
  };

  public void run() throws Exception {
    println("IMAGE_BASE=" + currentProgram.getImageBase());

    DecompInterface decompiler = new DecompInterface();
    decompiler.openProgram(currentProgram);
    for (long value : TARGETS) {
      Address entry = toAddr(value);
      Function function = getFunctionAt(entry);
      boolean created = false;
      if (function == null) {
        Instruction instruction = getInstructionAt(entry);
        if (instruction == null && !disassemble(entry)) {
          println("TARGET=" + entry + " STATUS=not_disassembled");
          continue;
        }
        function = createFunction(entry, "InfantryProbe_" + Long.toHexString(value));
        created = function != null;
      }
      if (function == null) {
        function = getFunctionContaining(entry);
      }
      println("\nTARGET=" + entry + " CREATED=" + created + " FUNCTION=" +
              (function == null ? "null" : function.getEntryPoint() + ".." +
               function.getBody().getMaxAddress()));
      if (function == null) {
        continue;
      }

      Reference[] references = getReferencesTo(entry);
      for (Reference reference : references) {
        println("XREF=" + reference.getFromAddress() + " TYPE=" +
                reference.getReferenceType());
      }

      DecompileResults result = decompiler.decompileFunction(
          function, 90, new ConsoleTaskMonitor());
      if (result.getDecompiledFunction() == null) {
        println("DECOMPILE_FAILED=" + result.getErrorMessage());
      } else {
        println("PSEUDOCODE_BEGIN\n" + result.getDecompiledFunction().getC() +
                "\nPSEUDOCODE_END");
      }

      InstructionIterator instructions =
          currentProgram.getListing().getInstructions(function.getBody(), true);
      while (instructions.hasNext()) {
        Instruction instruction = instructions.next();
        println("INSN=" + instruction.getAddress() + " " +
                instruction.toString());
      }
    }
    decompiler.dispose();
  }
}

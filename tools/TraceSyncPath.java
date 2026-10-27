import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.listing.Data;
import ghidra.util.task.ConsoleTaskMonitor;

public class TraceSyncPath extends ghidra.app.script.GhidraScript {
  private String refsTo(Address address) {
    StringBuilder out = new StringBuilder();
    ReferenceIterator it = currentProgram.getReferenceManager().getReferencesTo(address);
    while (it.hasNext()) {
      Reference ref = it.next();
      Function fn = getFunctionContaining(ref.getFromAddress());
      out.append("  XREF ").append(ref.getFromAddress()).append(" ")
         .append(fn == null ? "(no function)" : fn.getName() + " ENTRY=" + fn.getEntryPoint())
         .append(" TYPE=").append(ref.getReferenceType()).append("\n");
    }
    return out.toString();
  }

  private void dumpInstructions(long startVa, long endVa) throws Exception {
    Address cursor = currentProgram.getImageBase().add(startVa - 0x00400000L);
    Address end = currentProgram.getImageBase().add(endVa - 0x00400000L);
    Instruction ins = currentProgram.getListing().getInstructionAt(cursor);
    while (ins != null && ins.getAddress().compareTo(end) <= 0) {
      println(String.format("INSN VA=%s BYTES=%s LEN=%d TEXT=%s", ins.getAddress(),
          bytesToHex(ins.getBytes()), ins.getLength(), ins.toString()));
      ins = ins.getNext();
    }
  }

  private String bytesToHex(byte[] bytes) {
    StringBuilder out = new StringBuilder();
    for (byte b : bytes) out.append(String.format("%02x", b & 0xff));
    return out.toString();
  }

  public void run() throws Exception {
    long base = 0x00400000L;
    long[] sites = {0x0064CCF2L, 0x0064CCEBL, 0x0064CCF7L, 0x0064CCFCL, 0x0064CD01L,
                    0x0064CCBAL, 0x00647368L, 0x006475F0L, 0x0064DAA0L,
                    0x0064DAE0L, 0x0064DB00L, 0x0064DAB0L, 0x0064C68FL,
                    0x0064C6A0L, 0x0065C780L, 0x00650A90L, 0x006C8820L,
                    0x006C6F50L};
    DecompInterface decomp = new DecompInterface();
    decomp.openProgram(currentProgram);
    for (long site : sites) {
      Address addr = currentProgram.getImageBase().add(site - base);
      Function fn = getFunctionContaining(addr);
      println("\nSITE=" + addr + " FUNCTION=" +
              (fn == null ? "null" : fn.getName() + " ENTRY=" + fn.getEntryPoint()));
      if (fn != null) {
        DecompileResults result = decomp.decompileFunction(fn, 90, new ConsoleTaskMonitor());
        println(result.getDecompiledFunction() == null ?
                "DECOMP_FAIL " + result.getErrorMessage() : result.getDecompiledFunction().getC());
        println("CALLERS:\n" + refsTo(fn.getEntryPoint()));
      }
    }
    for (long va : new long[] {0x005D3490L, 0x00734E60L, 0x0064CCF2L}) {
      Address addr = currentProgram.getImageBase().add(va - base);
      println("\nREFERENCES TO " + addr + ":\n" + refsTo(addr));
    }
    println("\nFUN_0064DAB0 INSTRUCTION MAP:");
    dumpInstructions(0x0064DAB0L, 0x0064DE45L);
    println("\nFUN_00650A90 INSTRUCTION MAP:");
    dumpInstructions(0x00650A90L, 0x006516EFL);
    println("\nFUN_0065C780 INSTRUCTION MAP:");
    dumpInstructions(0x0065C780L, 0x0065C7C0L);
    Address cursor = currentProgram.getImageBase().add(0x0064c68fL - base);
    Address end = currentProgram.getImageBase().add(0x0064c720L - base);
    Instruction ins = currentProgram.getListing().getInstructionAt(cursor);
    while (ins != null && ins.getAddress().compareTo(end) <= 0) {
      println("DISASM " + ins.getAddress() + " " + ins + " " + ins.getBytes().length + "B");
      ins = ins.getNext();
    }
    Address crcTable = currentProgram.getImageBase().add(0x00b04474L - base);
    for (long offset = -4; offset <= 0x404; offset += 4) {
      Address cell = crcTable.add(offset);
      Data datum = currentProgram.getListing().getDefinedDataAt(cell);
      if (datum == null || !datum.isPointer()) continue;
      println("\nDATA XREFS TO " + cell + " VALUE=" + datum.getValue() + ":\n" + refsTo(cell));
    }
  }
}

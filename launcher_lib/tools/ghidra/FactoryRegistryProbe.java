import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;

public class FactoryRegistryProbe extends GhidraScript {
    private static final long[] TARGETS = {
        0x4c98b0L, 0x4ca770L, 0x4c9ff0L, 0x4ca1a0L,
        0x4faa10L, 0x4fb260L, 0x64dea0L
    };
    private static final long[] REGISTRY = {
        0xa83e30L, 0xa83e34L, 0xa83e38L, 0xa83e40L, 0xa83e44L
    };

    @Override
    public void run() throws Exception {
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (long value : TARGETS) {
            inspect(toAddr(value), decompiler);
        }
        for (long value : REGISTRY) {
            Address address = toAddr(value);
            println("=== REGISTRY XREFS " + address + " ===");
            for (Reference ref : currentProgram.getReferenceManager().getReferencesTo(address)) {
                Function owner = currentProgram.getFunctionManager()
                    .getFunctionContaining(ref.getFromAddress());
                println(ref.getFromAddress() + " " + ref.getReferenceType()
                    + " FUNCTION=" + (owner == null ? "<unknown>" : owner.getEntryPoint()));
            }
        }
        decompiler.dispose();
    }

    private void inspect(Address address, DecompInterface decompiler) throws Exception {
        Function function = currentProgram.getFunctionManager().getFunctionContaining(address);
        println("=== TARGET " + address + " ===");
        if (function == null) {
            println("FUNCTION unresolved");
            Instruction instruction = currentProgram.getListing().getInstructionAt(address);
            for (int i = 0; i < 96 && instruction != null; i++) {
                println(instruction.getAddress() + " " + instruction);
                instruction = instruction.getNext();
            }
            return;
        }
        println("FUNCTION " + function.getEntryPoint() + " " + function.getName());
        println("BODY " + function.getBody());
        for (Reference ref : currentProgram.getReferenceManager()
            .getReferencesTo(function.getEntryPoint())) {
            println("CALLER " + ref.getFromAddress() + " " + ref.getReferenceType());
        }
        InstructionIterator iterator = currentProgram.getListing()
            .getInstructions(function.getBody(), true);
        while (iterator.hasNext()) {
            Instruction instruction = iterator.next();
            println(instruction.getAddress() + " " + instruction);
        }
        DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
        println("PSEUDOCODE");
        println(result.getDecompiledFunction() == null
            ? "<unavailable>"
            : result.getDecompiledFunction().getC());
        println("DECOMPILER_MESSAGE " + result.getErrorMessage());
    }
}

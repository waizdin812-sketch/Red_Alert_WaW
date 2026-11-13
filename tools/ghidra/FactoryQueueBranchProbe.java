// Read-only probe for the empty-Factory queue restart and cleanup branches.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;

public class FactoryQueueBranchProbe extends GhidraScript {
    private static final long[] TARGETS = {
        0x4ca5a0L, 0x4faa10L, 0x4fb0e0L, 0x4ca1a0L, 0x4c9ff0L,
        0x5f7900L, 0x4fa350L,
        0x4500f0L, 0x50a5c0L, 0x4fdd10L, 0x509140L,
        0x452260L, 0x452360L, 0x445880L, 0x44f820L
    };

    @Override
    public void run() throws Exception {
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (long value : TARGETS) {
            inspect(toAddr(value), decompiler);
        }
        decompiler.dispose();
    }

    private void inspect(Address address, DecompInterface decompiler) throws Exception {
        Function function = currentProgram.getFunctionManager().getFunctionContaining(address);
        if (function == null) {
            function = currentProgram.getFunctionManager().getFunctionAt(address);
        }
        if (function == null && address.getOffset() == 0x5f7900L) {
            disassemble(address);
            function = createFunction(address, null);
        }
        println("=== TARGET " + address + " ===");
        if (function == null) {
            println("FUNCTION unresolved");
            printReferences(address);
            return;
        }

        println("FUNCTION " + function.getEntryPoint() + " " + function.getName());
        println("BODY " + function.getBody());
        printReferences(function.getEntryPoint());
        println("INSTRUCTIONS");
        InstructionIterator instructions = currentProgram.getListing()
            .getInstructions(function.getBody(), true);
        while (instructions.hasNext()) {
            Instruction instruction = instructions.next();
            println(instruction.getAddress() + " " + instruction);
        }

        DecompileResults result = decompiler.decompileFunction(function, 90, monitor);
        println("PSEUDOCODE");
        println(result.getDecompiledFunction() == null
            ? "<unavailable>"
            : result.getDecompiledFunction().getC());
        println("DECOMPILER_MESSAGE " + result.getErrorMessage());
    }

    private void printReferences(Address destination) {
        for (Reference reference : currentProgram.getReferenceManager().getReferencesTo(destination)) {
            Function source = currentProgram.getFunctionManager()
                .getFunctionContaining(reference.getFromAddress());
            println("XREF " + reference.getFromAddress() + " " + reference.getReferenceType()
                + " SOURCE_FUNCTION=" + (source == null ? "<unknown>" : source.getEntryPoint()));
        }
    }
}

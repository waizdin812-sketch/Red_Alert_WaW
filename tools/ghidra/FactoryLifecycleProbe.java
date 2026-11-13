// Read-only focused Ghidra probe for Factory.Object lifecycle candidates.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.RefType;

public class FactoryLifecycleProbe extends GhidraScript {
    private static final long[] TARGETS = {
        0x4c98b0L, 0x4c9c70L, 0x4c9e10L, 0x4c9ff0L,
        0x4ca1a0L, 0x4ca430L, 0x4ca580L, 0x4cc9a0L, 0x4cd6a0L,
        0x64c380L, 0x64dea0L, 0xc2efb4L
    };

    @Override
    public void run() throws Exception {
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (long value : TARGETS) {
            inspect(toAddr(value), decompiler);
        }
        listDirectOffset58Writes();
        decompiler.dispose();
    }

    private void inspect(Address requested, DecompInterface decompiler) throws Exception {
        Function function = currentProgram.getFunctionManager().getFunctionContaining(requested);
        if (function == null && isVirtualOrUnreferencedEntry(requested)) {
            Instruction instruction = currentProgram.getListing().getInstructionAt(requested);
            if (instruction == null) {
                disassemble(requested);
            }
            function = currentProgram.getFunctionManager().getFunctionAt(requested);
            if (function == null) {
                function = createFunction(requested, null);
            }
        }

        println("=== TARGET " + requested + " ===");
        if (function == null) {
            println("FUNCTION unresolved");
            printReferences(requested);
            return;
        }

        println("FUNCTION " + function.getEntryPoint() + " " + function.getName());
        println("BODY " + function.getBody());
        println("CALLERS");
        printReferences(function.getEntryPoint());

        if (requested.getOffset() == 0x4c9e10L
            || requested.getOffset() == 0x4ca430L
            || requested.getOffset() == 0x4ca580L
            || requested.getOffset() == 0x4cc9a0L
            || requested.getOffset() == 0x4cd6a0L
            || requested.getOffset() == 0x4c9ff0L
            || requested.getOffset() == 0x4ca1a0L
            || requested.getOffset() == 0xc2efb4L) {
            println("INSTRUCTIONS");
            InstructionIterator iterator = currentProgram.getListing()
                .getInstructions(function.getBody(), true);
            while (iterator.hasNext()) {
                Instruction instruction = iterator.next();
                println(instruction.getAddress() + " " + instruction);
            }
        }

        if (requested.getOffset() == 0x4c9e10L
            || requested.getOffset() == 0x4ca430L
            || requested.getOffset() == 0x4ca580L
            || requested.getOffset() == 0x4cc9a0L
            || requested.getOffset() == 0x4cd6a0L
            || requested.getOffset() == 0xc2efb4L) {
            DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
            println("PSEUDOCODE");
            println(result.getDecompiledFunction() == null
                ? "<unavailable>"
                : result.getDecompiledFunction().getC());
            println("DECOMPILER_MESSAGE " + result.getErrorMessage());
        }
    }

    private boolean isVirtualOrUnreferencedEntry(Address address) {
        long value = address.getOffset();
        return value == 0x4c9e10L || value == 0x4ca430L || value == 0x4ca580L;
    }

    private void printReferences(Address destination) {
        for (Reference reference : currentProgram.getReferenceManager().getReferencesTo(destination)) {
            Function source = currentProgram.getFunctionManager()
                .getFunctionContaining(reference.getFromAddress());
            println("XREF " + reference.getFromAddress() + " " + reference.getReferenceType()
                + " SOURCE_FUNCTION=" + (source == null ? "<unknown>" : source.getEntryPoint()));
        }
    }

    private void listDirectOffset58Writes() {
        int count = 0;
        int nonStackCount = 0;
        InstructionIterator iterator = currentProgram.getListing().getInstructions(true);
        println("=== DIRECT DESTINATION +0x58 MEMORY WRITES ===");
        while (iterator.hasNext()) {
            Instruction instruction = iterator.next();
            if (instruction.getNumOperands() == 0) {
                continue;
            }
            String destination = instruction.getDefaultOperandRepresentation(0).toLowerCase();
            if (!destination.contains("+ 0x58]")) {
                continue;
            }
            RefType referenceType = instruction.getOperandRefType(0);
            if (instruction.getAddress().getOffset() == 0x4c98fdL
                || instruction.getAddress().getOffset() == 0x4c9da4L
                || instruction.getAddress().getOffset() == 0x4ca0ffL) {
                println("KNOWN_SITE_ACCESS " + instruction.getAddress()
                    + " operandType=" + instruction.getOperandType(0)
                    + " refType=" + referenceType
                    + " refWrite=" + (referenceType != null && referenceType.isWrite())
                    + " instruction=" + instruction);
            }
            if (referenceType == null || !referenceType.isWrite()) {
                continue;
            }
            int bracket = destination.indexOf('[');
            int displacement = destination.indexOf('+', bracket);
            String base = bracket >= 0 && displacement > bracket
                ? destination.substring(bracket + 1, displacement).trim()
                : "";
            boolean stackBased = base.equals("esp") || base.equals("ebp");
            Function owner = currentProgram.getFunctionManager()
                .getFunctionContaining(instruction.getAddress());
            println((stackBased ? "STACK_WRITE58 " : "NONSTACK_WRITE58 ")
                + instruction.getAddress() + " " + instruction
                + " FUNCTION=" + (owner == null ? "<unknown>" : owner.getEntryPoint()));
            count++;
            if (!stackBased) {
                nonStackCount++;
            }
        }
        println("DIRECT_DESTINATION_PLUS_58_MEMORY_WRITE_COUNT " + count);
        println("NONSTACK_DESTINATION_PLUS_58_MEMORY_WRITE_COUNT " + nonStackCount);
    }
}

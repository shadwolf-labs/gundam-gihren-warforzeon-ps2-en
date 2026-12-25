// Exports every function as C using several decompilers at once: OUT_DIR THREADS -> decomp.c, functions.tsv
// @category PS2
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
public class ExportPar extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs(); File out = new File(a[0]); out.mkdirs(); int n = Integer.parseInt(a[1]);
        List<Function> fs = new ArrayList<>(); for (Function f : currentProgram.getFunctionManager().getFunctions(true)) if (!f.isThunk() && !f.isExternal()) fs.add(f);
        String[] txt = new String[fs.size()]; java.util.concurrent.atomic.AtomicInteger next = new java.util.concurrent.atomic.AtomicInteger();
        ExecutorService ex = Executors.newFixedThreadPool(n); List<Future<?>> w = new ArrayList<>();
        for (int k = 0; k < n; k++) w.add(ex.submit(() -> {
            DecompInterface di = new DecompInterface(); di.openProgram(currentProgram); int i;
            while ((i = next.getAndIncrement()) < txt.length) {
                DecompileResults r = di.decompileFunction(fs.get(i), 40, monitor);
                txt[i] = r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// decompile failed: " + r.getErrorMessage();
            }
            di.dispose(); return null; }));
        for (Future<?> f : w) f.get(); ex.shutdown();
        try (PrintWriter c = new PrintWriter(new File(out, "decomp.c"), "UTF-8"); PrintWriter t = new PrintWriter(new File(out, "functions.tsv"), "UTF-8")) {
            for (int i = 0; i < txt.length; i++) { Function f = fs.get(i); c.println("// ==== " + f.getEntryPoint() + " " + f.getName()); c.println(txt[i]);
                t.println(f.getEntryPoint() + "\t" + f.getName() + "\t" + f.getBody().getNumAddresses()); }
        }
        println("exported " + txt.length);
    }
}

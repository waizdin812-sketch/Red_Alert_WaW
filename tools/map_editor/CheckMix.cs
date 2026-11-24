using MapEditorLibrary.CCEngine;
var root = args[0];
foreach (var name in new[]{"expandmd99.mix","expandmd98.mix","expandmd96.mix","expandmd95.mix","expandmd94.mix","langmd.mix","language.mix","ra2md.mix","ra2.mix"})
{
    var mix = new MixFile();
    mix.Parse(Path.Combine(root,name));
    var entries = mix.GetEntries();
    Console.WriteLine($"{name}: {entries.Count} entries");
    foreach (var file in new[]{"rulesmd.ini","artmd.ini","ra2md.csf","cachemd.mix","localmd.mix","isotemmd.mix"})
    {
        var item = mix.GetEntry(MixFile.GetFileID(file));
        if (item == null) continue;
        mix.OpenFile();
        var data = mix.GetFileData(item.Value.Offset,item.Value.Size);
        mix.CloseFile();
        Console.WriteLine($"  {file}: {data.Length} bytes");
    }
}

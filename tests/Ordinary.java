import ani.rss.download.BaseDownload;
import ani.rss.entity.Ani;
import ani.rss.entity.Item;
import ani.rss.util.other.ConfigUtil;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** Invoke the official download API with an artificial, single-file torrent. */
class Ordinary {
    public static void main(String[] args) throws Exception {
        var config = ConfigUtil.CONFIG;
        config.setDownloadToolType("OpenList").setDownloadToolUsername("123Pan")
                .setDownloadToolHost(args[0]).setDownloadToolPassword("local-test")
                .setRename(true).setDownloadPathTemplate("/anime/${title}");
        var downloader = (BaseDownload) Class.forName("ani.rss.download.OpenList").getConstructor().newInstance();
        var torrent = Files.writeString(Path.of("episode.torrent"),
                "d4:infod6:lengthi100e4:name6:01.mkv6:pieces20:00000000000000000000ee");
        var ani = new Ani().setTitle("Test").setCustomTagsEnable(false);
        var item = new Item().setMaster(true).setSubgroup("Test").setReName("Test E01");
        if (!downloader.download(ani, item, "/anime/Archive", torrent.toFile())) {
            throw new AssertionError("Download failed");
        }
        var tasks = downloader.getTorrentsInfos();
        if (tasks.size() != 1 || !tasks.getFirst().finished()
                || !tasks.getFirst().getFilesSupplier().get().equals(List.of("Test E01.mkv"))) {
            throw new AssertionError("Missing verified file");
        }
    }
}

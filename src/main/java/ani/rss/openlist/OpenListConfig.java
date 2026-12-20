package ani.rss.openlist;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.experimental.Accessors;

/**
 * OpenList connection settings owned by the plugin.
 * ANI-RSS v4.1.0 removed ani.rss.config.OpenListConfig, so the plugin no longer
 * relies on a host-provided implementation.
 */
@Data
@Accessors(chain = true)
@AllArgsConstructor
@NoArgsConstructor
public class OpenListConfig {
    private String server;
    private String apiKey;
}

package ani.rss.download;

import ani.rss.entity.Config;
import ani.rss.entity.torrent.TorrentsInfo;
import cn.hutool.core.util.ReflectUtil;
import cn.hutool.core.util.StrUtil;

import java.util.HashMap;
import java.util.Map;

record OpenListSettings(String host, String token, String provider, int timeout, long retries) {
    static final String AUTO = "auto";

    static OpenListSettings from(Config config) {
        Map<?, ?> values = pluginParams(config);
        Map<?, ?> previous = values.get("OpenList") instanceof Map<?, ?> openList ? openList : Map.of();
        // The enhanced 4.0.2 host groups fields by downloader. Stock 4.0.3 uses one shared map.
        String legacyProvider = config.getDownloadToolUsername();
        int legacyTimeout = Integer.getInteger("openlist.timeout", 60);
        long legacyRetries = Long.getLong("openlist.retries", 5L);
        if (ReflectUtil.hasField(Config.class, "openListDownloadTimeout")) {
            legacyProvider = (String) ReflectUtil.getFieldValue(config, "provider");
            legacyTimeout = number(ReflectUtil.getFieldValue(config, "openListDownloadTimeout"), legacyTimeout).intValue();
            legacyRetries = number(ReflectUtil.getFieldValue(config, "openListDownloadRetryNumber"), legacyRetries).longValue();
        }
        Map<?, ?> fields = values;
        if (!previous.isEmpty()) {
            Map<Object, Object> merged = new HashMap<>(previous);
            merged.putAll(values);
            fields = merged;
        }
        String host = string(fields, "openlistHost", config.getDownloadToolHost());
        String token = string(fields, "openlistToken", config.getDownloadToolPassword());
        String provider = string(fields, "openlistProvider", string(previous, "provider", legacyProvider));
        int timeout = number(fields.get("openlistTimeout"), number(previous.get("timeout"), legacyTimeout)).intValue();
        long retries = number(fields.get("openlistRetries"), number(previous.get("retries"), legacyRetries)).longValue();
        return new OpenListSettings(host, token, StrUtil.blankToDefault(provider, AUTO), timeout, retries);
    }

    private static Map<?, ?> pluginParams(Config config) {
        if (ReflectUtil.hasField(Config.class, "downloadPluginParams")
                && ReflectUtil.getFieldValue(config, "downloadPluginParams") instanceof Map<?, ?> params) {
            return params;
        }
        return Map.of();
    }

    private static String string(Map<?, ?> values, String key, String fallback) {
        return values.get(key) instanceof String text ? StrUtil.blankToDefault(text, fallback) : fallback;
    }

    private static Number number(Object value, Number fallback) {
        return value instanceof Number number ? number : fallback;
    }

    static void setOptional(Object target, String field, Object value) {
        if (ReflectUtil.hasField(target.getClass(), field)) {
            ReflectUtil.setFieldValue(target, field, value);
        }
    }

    static void attachContext(TorrentsInfo info, OpenListTaskStore.Task task) {
        setOptional(info, "startTime", task.getSubmittedAt());
        setOptional(info, "collectionNotification", OpenListCollectionNotifications.subject(task));
    }
}

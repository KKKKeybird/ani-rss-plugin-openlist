package ani.rss.download;

import ani.rss.entity.Config;
import ani.rss.entity.torrent.TorrentsInfo;
import cn.hutool.core.util.ReflectUtil;
import cn.hutool.core.util.StrUtil;

import java.util.Map;

/** Stock hosts expose three connection fields. Extended hosts provide per-plugin settings. */
record OpenListSettings(String provider, int timeout, long retries) {
    static OpenListSettings from(Config config) {
        if (ReflectUtil.hasField(Config.class, "downloadPluginParams")
                && ReflectUtil.getFieldValue(config, "downloadPluginParams") instanceof Map<?, ?> plugins
                && plugins.get("OpenList") instanceof Map<?, ?> values) {
            return new OpenListSettings((String) values.get("provider"),
                    number(values.get("timeout"), 60).intValue(), number(values.get("retries"), 5).longValue());
        }
        if (ReflectUtil.hasField(Config.class, "openListDownloadTimeout")) {
            return new OpenListSettings((String) ReflectUtil.getFieldValue(config, "provider"),
                    number(ReflectUtil.getFieldValue(config, "openListDownloadTimeout"), 60).intValue(),
                    number(ReflectUtil.getFieldValue(config, "openListDownloadRetryNumber"), 5).longValue());
        }
        return new OpenListSettings(StrUtil.blankToDefault(config.getDownloadToolUsername(), "115 Open"),
                Integer.getInteger("openlist.timeout", 60), Long.getLong("openlist.retries", 5L));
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

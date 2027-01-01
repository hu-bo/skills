# 火山方舟生成 API 参考(AI 应用开发工程师)

> 模型 ID 带日期后缀会随版本更新(如 `doubao-seedance-2-0-260128`),实施前以方舟控制台"模型列表"当前可用 ID 为准。以下参数结构来自官方文档(2026-12 时点)。

## 0. 总览

- **Base URL**: `https://ark.cn-beijing.volces.com/api/v3`
- **鉴权**: `Authorization: Bearer $ARK_API_KEY`(长效 Key,方舟控制台获取)。密钥只放主进程/服务端环境变量,不进代码仓库。
- **模型家族分工**:
  - **Seedream**(图像):文生图、图生图(单图/多图参考)、组图、图层拆分。同步返回。
  - **Seedance**(视频):文生视频、图生视频(首帧/首尾帧)、全模态参考生视频、视频编辑/延长。异步任务,需轮询或回调。
  - 用户口中的"seedance 文生图"实际应路由到 Seedream;写代码前先确认任务类型属于哪家。
- 开通门槛:Seedance 系列通常要求账户余额 > 200 元或购买资源包。

## 1. Seedream 图片生成(文生图 / 图生图)

`POST /images/generations` — **同步**接口,直接返回图片。

```jsonc
// 文生图
{
  "model": "doubao-seedream-5-0-pro-<日期>",   // 或 5.5 / 5.0-flash / 4.0
  "prompt": "2D 国漫风格,少年主角三视图设定,正面/侧面/背面,白色背景,全身,黑发红披风",
  "size": "2K",                 // 档位: 1K/1.5K/2K(5.x) 或 1K/2K/4K(4.0);也可 "宽x高" 如 "2048x2048"
  "response_format": "url",     // url | b64_json
  "output_format": "png",       // png | jpeg
  "watermark": false            // ⚠️ 默认 true!商用管线务必显式传 false
}
// 图生图: 加 "image": "https://... 或 data:image/png;base64,..."(单张)或数组(多参考图)
```

关键参数与限制:

| 参数 | 说明 |
| --- | --- |
| `image` | 参考图,URL 或 Base64(`data:image/<格式小写>;base64,...`)。5.x 最多 10 张,4.0 最多 14 张。单张 ≤30MB,宽高比 [1/16,16],总像素 [196, 6000×6000] |
| `size` | 档位与"宽x高"两种方式**不可混用**。指定像素时须同时满足总像素区间与宽高比区间(5.0 系: [1280×720, 4624220]) |
| `watermark` | **默认 `true`**(右下角"AI 生成")。与视频接口默认 false 相反,极易踩坑 |
| `response_format` | `url` 时**链接 24 小时失效**,必须立即下载;`b64_json` 直接拿数据 |
| `sequential_image_generation` | 仅 Seedream 4.0 支持组图(`auto`),配 `sequential_image_generation_options.max_images`(≤15) |
| `background` | `transparent` 输出 RGBA 透明图(5.5 支持文生透明;5.0 系图生透明仅 1 张参考图且输入须带透明通道),贴图/立绘素材用 |
| `layer_decomposition` | 5.x 图层拆分:单图 → 底图 + 多图层(带 z_index/bounding_box),做可编辑素材用 |
| `stream` | 仅 4.0 支持流式 |

响应:`data[]`(url/b64_json、size、output_format)、`usage.generated_images`(按成功张数计费)、`usage.output_tokens`。组图场景单张失败在 `data[].error`,整单失败在顶层 `error`。

## 2. Seedance 视频生成(文生视频 / 图生视频)

`POST /contents/generations/tasks` — **异步**,返回任务 `id`,再查询取结果。

```jsonc
// 文生视频
{
  "model": "doubao-seedance-2-0-<日期>",
  "content": [{ "type": "text", "text": "少年拔剑转身,披风扬起,镜头缓慢推近,眼神坚定" }],
  "resolution": "720p",     // 480p/720p/1080p/4k,按模型支持
  "ratio": "9:16",          // 16:9/4:3/1:1/3:4/9:16/21:9/adaptive;漫剧竖屏用 9:16
  "duration": 5,            // 2.5/2.6 系: [4,30] 或 -1;2.0 系: [4,15] 或 -1
  "generate_audio": true,   // 有声视频(人声/音效/BGM 自动配);台词放双引号内效果更好
  "watermark": false
}
// 图生视频-首帧: content 加 { "type":"image_url", "image_url":{"url":"..."}, "role":"first_frame" }
// 图生视频-首尾帧: 两个 image_url,role 分别为 first_frame / last_frame(必填)
// 全模态参考: role 均为 reference_image(与首帧/首尾帧模式互斥,不可混用)
```

content 元素类型:`text` / `image_url` / `video_url`(role=reference_video)/ `audio_url`(role=reference_audio)/ `draft_task`(样片转正式)。

关键参数:

| 参数 | 说明 |
| --- | --- |
| `resolution` | 2.6:720p/1080p/4k;2.6-flash:480p/720p/1080p;2.0:480p–4k。1080p/4K 为 10bit H.265,部分播放器不兼容 |
| `ratio` | 首帧/首尾帧/编辑/延长任务**只支持 `adaptive`**(跟随输入素材宽高比);文生视频可指定 |
| `duration` | `-1` = 模型自选(计费不可控)。返回值是"总帧数/24 向下取整"的约数 |
| `generate_audio` | 默认 true。对白写法:`男人说:"你记住,以后不可以用手指指月亮。"` |
| `return_last_frame` | **多镜头串联关键**:返回尾帧 jpeg,作为下一镜 first_frame |
| `draft` | 样片模式(仅 2.5):480p 预览,确认后凭 draft 任务 ID 出正片;ID 有效期 14 天 |
| `output_format` | mp4(通用)/ mov(专业调色,H.264+yuv444p+PCM) |
| `callback_url` | 状态变更回调(结构同查询接口);桌面端无公网地址时用轮询 |
| `execution_expires_after` | 任务超时阈值,默认 48h,范围 [3600,259200] |
| `priority` | 0–9,同 Endpoint 内插队 |

素材硬限制:图片单张 <30MB、宽高比 [0.4,2.5]、边长 [300,6000]px;视频 mp4/mov、单个 ≤200MB、时长 2–30s(2.0 系 2–15s)、fps [24,60];音频 wav/mp3 ≤15MB。请求体总大小 ≤64MB,**大文件勿用 Base64**,传公网 URL 或素材 ID(`asset://<ID>`)。

**真人人脸**:不支持直接上传含真人人脸的参考图/视频;可用平台预置虚拟人像、已授权素材,或本账号 30 天内 Seedance 生成的含人脸产物做二次创作。

### 查询任务

`GET /contents/generations/tasks/{id}` → `status`: `queued | running | succeeded | failed | expired`;成功后 `content.video_url` 取产物。**任务 ID 有效期 7 天**(draft 14 天),产物及时下载。另有 `GET /contents/generations/tasks` 列表查询(带筛选)。

轮询建议:提交后前 30s 每 5s 一次,之后每 10s 一次;单任务设总超时(如 15 分钟)后转"结果未知"态,提示用户刷新核对而非重复提交。

### 参数传入方式

body 直传(强校验,推荐)或提示词后缀 `--rs 720p --rt 16:9 --dur 5 --wm true`(弱校验,错了可能被忽略)。产品代码一律用 body 直传。

## 3. 错误处理分类

| 类别 | 典型信号 | 处理 |
| --- | --- | --- |
| 参数错误 | 400 / `InvalidParameter.*`(含 TaskTypeConstraint、TaskTypeMismatch) | 修参重提,不重试原请求;编辑任务检查 ratio=adaptive、duration=-1、待编辑视频 4–30s |
| 内容审核 | SensitiveContent 类错误码 | 提示用户改写提示词/换素材,标注被拒镜头,不自动重试 |
| 限流 | 429 / IPM 超限 | 指数退避(1s→2s→4s…),队列层做并发上限与令牌桶 |
| 服务异常 | 5xx / 任务 failed | 可重试 1–2 次;仍失败转人工,记录任务 ID |
| 任务过期 | status=expired | 提示重新提交;缩短 execution_expires_after 加快失败反馈 |

注意**异步报错**:全模态任务创建成功后仍可能在执行期报 `InvalidParameter.TaskTypeConstraint`,轮询时要处理"提交成功但执行失败"。

## 4. Node/TS 最小示例(主进程侧)

```ts
const BASE = "https://ark.cn-beijing.volces.com/api/v3";
const headers = {
  Authorization: `Bearer ${process.env.ARK_API_KEY}`,
  "Content-Type": "application/json",
};

// 文生图(同步)
async function generateImage(prompt: string) {
  const res = await fetch(`${BASE}/images/generations`, {
    method: "POST", headers,
    body: JSON.stringify({
      model: IMAGE_MODEL_ID, prompt,
      size: "2K", response_format: "url", watermark: false,
    }),
  });
  if (!res.ok) throw new Error(`image gen failed: ${res.status} ${await res.text()}`);
  const json = await res.json() as { data: { url?: string }[] };
  return json.data[0].url!;   // ⚠️ 24h 失效,立刻下载落盘
}

// 图生视频(异步: 提交 + 轮询)
async function generateVideoFromFirstFrame(prompt: string, firstFrameUrl: string) {
  const submit = await fetch(`${BASE}/contents/generations/tasks`, {
    method: "POST", headers,
    body: JSON.stringify({
      model: VIDEO_MODEL_ID,
      content: [
        { type: "text", text: prompt },
        { type: "image_url", image_url: { url: firstFrameUrl }, role: "first_frame" },
      ],
      resolution: "720p", duration: 5, watermark: false, return_last_frame: true,
    }),
  });
  const { id } = (await submit.json()) as { id: string };
  for (;;) {
    await sleep(5000);
    const q = await fetch(`${BASE}/contents/generations/tasks/${id}`, { headers });
    const task = (await q.json()) as any;
    if (task.status === "succeeded") return task; // task.content.video_url + last_frame
    if (["failed", "expired"].includes(task.status)) throw new Error(`${task.status}: ${JSON.stringify(task)}`);
    // queued / running → 继续
  }
}
```

## 5. 成本控制要点

- 视频费用 ≈ 单价(按分辨率档位)× 时长秒数;漫剧管线默认 720p 出片,成片需高清再对选定镜头升 1080p 重出。
- 关键帧先用 Seedream 图确认构图/角色,满意后才进 Seedance 图生视频——图便宜、视频贵,把试错留在图片环节。
- 样片模式(draft,480p)用于确认镜头调度,再转正式。
- `usage` 字段逐任务记账(图片按张、视频按秒),产品内做单集成本统计。
- 关注官方限时优惠与节省计划(Seedance flash 系曾有 8 折活动)。

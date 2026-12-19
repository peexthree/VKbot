"""Автоматический кросс-постинг Reels (VK Клипы / видео) и каруселей в сообщество ВКонтакте."""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
from typing import Any

import aiohttp
from loguru import logger

VK_API_BASE = "https://api.vk.com/method"
VK_API_VERSION = "5.199"
DEFAULT_VK_GROUP_ID = "219181948"
VK_BOT_LINK = "https://vk.me/club219181948"


def adapt_caption_for_vk(caption: str) -> str:
    """Адаптирует Instagram-описание под ВКонтакте с прямой ссылкой на VK-бота."""
    text = caption
    replacements = [
        (r"по ссылке в шапке профиля", f"в нашем VK-боте 👉 {VK_BOT_LINK}"),
        (r"в боте в шапке профиля", f"в нашем VK-боте 👉 {VK_BOT_LINK}"),
        (r"в шапке профиля", f"по ссылке 👉 {VK_BOT_LINK}"),
        (r"в Директ", "в личные сообщения"),
        (r"свайпай влево", "листай фото"),
        (r"листай карусель", "листай фото"),
    ]
    for pattern, repl in replacements:
        text = re.sub(pattern, repl, text, flags=re.IGNORECASE)

    if "vk.me/" not in text and "vk.com/" not in text and "vk.ru/" not in text:
        text = f"{text}\n\n🔮 Забрать бесплатную Карту Дня: {VK_BOT_LINK}"

    # ВКонтакте не любит простыни из 7-10 хештегов: оставляем максимум 3
    lines = text.splitlines()
    cleaned_lines = []
    for line in lines:
        tags = re.findall(r"#[\wа-яА-ЯёЁ]+", line)
        if len(tags) > 3 and line.strip().startswith("#"):
            cleaned_lines.append(" ".join(tags[:3]))
        else:
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


async def _vk_call(
    session: aiohttp.ClientSession,
    method: str,
    token: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    payload = {**params, "access_token": token, "v": VK_API_VERSION}
    async with session.post(f"{VK_API_BASE}/{method}", data=payload) as resp:
        data = await resp.json(content_type=None)
        if "error" in data:
            raise RuntimeError(f"VK {method} error: {data['error']}")
        return data.get("response", {})


async def crosspost_reel_to_vk(
    video_url: str,
    title: str,
    caption: str,
) -> dict[str, Any]:
    """Публикует Reels в VK-сообщество: сначала пробует VK Клипы (shortVideo.create), при ошибке — видео-пост на стену."""
    token = os.getenv("VK_USER_TOKEN", "").strip()
    group_id = int((os.getenv("VK_GROUP_ID") or DEFAULT_VK_GROUP_ID).strip().lstrip("-"))
    if not token:
        return {"ok": False, "skipped": "VK_USER_TOKEN not set"}

    vk_caption = adapt_caption_for_vk(caption)
    timeout = aiohttp.ClientTimeout(total=180)
    tmp_path: str | None = None

    try:
        fd, tmp_path = tempfile.mkstemp(prefix="vk_reel_", suffix=".mp4")
        os.close(fd)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            file_size = 0
            async with session.get(video_url) as vr:
                if vr.status >= 400:
                    return {"ok": False, "error": f"Failed to download video: HTTP {vr.status}"}
                with open(tmp_path, "wb") as out_f:
                    async for chunk in vr.content.iter_chunked(65536):
                        out_f.write(chunk)
                        file_size += len(chunk)

            # Попытка 1: VK Клипы (shortVideo.create)
            try:
                sv_resp = await _vk_call(
                    session,
                    "shortVideo.create",
                    token,
                    {
                        "group_id": group_id,
                        "description": vk_caption,
                        "wallpost": 1,
                        "file_size": file_size,
                    },
                )
                upload_url = sv_resp.get("upload_url")
                if upload_url:
                    with open(tmp_path, "rb") as vf:
                        form = aiohttp.FormData()
                        form.add_field("file", vf, filename="reel.mp4", content_type="video/mp4")
                        async with session.post(upload_url, data=form) as ur:
                            ubody = await ur.json(content_type=None)
                            if ur.status < 400 and "error" not in ubody:
                                logger.info(f"VK Clip cross-posted: {title} -> {ubody}")
                                return {"ok": True, "type": "clip", "response": ubody}
            except Exception as clip_err:
                logger.info(f"VK shortVideo.create unavailable, falling back to video.save: {clip_err}")

            # Попытка 2 (fallback): видео на стену сообщества (video.save + wallpost=1)
            vs_resp = await _vk_call(
                session,
                "video.save",
                token,
                {
                    "group_id": group_id,
                    "name": title[:128],
                    "description": vk_caption,
                    "wallpost": 1,
                },
            )
            upload_url = vs_resp.get("upload_url")
            if not upload_url:
                return {"ok": False, "error": f"No upload_url in video.save: {vs_resp}"}

            with open(tmp_path, "rb") as vf:
                form = aiohttp.FormData()
                form.add_field("video_file", vf, filename="reel.mp4", content_type="video/mp4")
                async with session.post(upload_url, data=form) as ur:
                    ubody = await ur.json(content_type=None)
                    if ur.status >= 400 or "error" in ubody:
                        return {"ok": False, "error": f"VK video upload failed: {ubody}"}

            vid = vs_resp.get("video_id")
            logger.info(f"VK video wallpost cross-posted: {title} -> video-{group_id}_{vid}")
            return {"ok": True, "type": "video", "video_id": vid}
    except Exception as e:
        logger.warning(f"VK reel cross-post error ({title}): {e}")
        return {"ok": False, "error": str(e)}
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


async def crosspost_carousel_to_vk(
    slides: list[str],
    caption: str,
) -> dict[str, Any]:
    """Публикует карусель (до 10 фото) одним постом на стену VK-сообщества."""
    token = os.getenv("VK_USER_TOKEN", "").strip()
    group_id = int((os.getenv("VK_GROUP_ID") or DEFAULT_VK_GROUP_ID).strip().lstrip("-"))
    if not token:
        return {"ok": False, "skipped": "VK_USER_TOKEN not set"}

    vk_caption = adapt_caption_for_vk(caption)
    timeout = aiohttp.ClientTimeout(total=120)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            srv = await _vk_call(
                session,
                "photos.getWallUploadServer",
                token,
                {"group_id": group_id},
            )
            upload_url = srv.get("upload_url")
            if not upload_url:
                return {"ok": False, "error": f"No upload_url: {srv}"}

            attachments: list[str] = []
            for idx, slide_url in enumerate(slides[:10], start=1):
                is_video = slide_url.lower().split("?")[0].endswith((".mp4", ".mov"))
                try:
                    if is_video:
                        # Видео-слайд (обложка видео-карусели) грузим через video.save (wallpost=0)
                        fd, tmp_v = tempfile.mkstemp(prefix=f"vk_cslide_{idx}_", suffix=".mp4")
                        os.close(fd)
                        try:
                            async with session.get(slide_url) as vr:
                                if vr.status >= 400:
                                    logger.warning(f"VK carousel slide {idx} download HTTP {vr.status}")
                                    continue
                                with open(tmp_v, "wb") as out_f:
                                    async for chunk in vr.content.iter_chunked(65536):
                                        out_f.write(chunk)
                            vs_resp = await _vk_call(
                                session,
                                "video.save",
                                token,
                                {"group_id": group_id, "name": f"АНТИ-ТАР · Слайд {idx}", "wallpost": 0},
                            )
                            v_up = vs_resp.get("upload_url")
                            vid = vs_resp.get("video_id")
                            if v_up and vid:
                                with open(tmp_v, "rb") as vf:
                                    vform = aiohttp.FormData()
                                    vform.add_field("video_file", vf, filename=f"slide_{idx:02d}.mp4", content_type="video/mp4")
                                    async with session.post(v_up, data=vform) as vur:
                                        vbody = await vur.json(content_type=None)
                                        if vur.status < 400 and "error" not in vbody:
                                            attachments.append(f"video-{group_id}_{vid}")
                                        else:
                                            logger.warning(f"VK carousel video slide {idx} upload failed: {vbody}")
                        finally:
                            if os.path.exists(tmp_v):
                                try:
                                    os.remove(tmp_v)
                                except OSError:
                                    pass
                        await asyncio.sleep(0.45)
                        continue

                    async with session.get(slide_url) as ir:
                        if ir.status >= 400:
                            logger.warning(f"VK carousel slide {idx} HTTP {ir.status}: {slide_url}")
                            continue
                        img_bytes = await ir.read()

                    saved = None
                    for attempt in range(2):
                        form = aiohttp.FormData()
                        form.add_field("photo", img_bytes, filename=f"slide_{idx:02d}.jpg", content_type="image/jpeg")
                        async with session.post(upload_url, data=form) as ur:
                            up = await ur.json(content_type=None)
                        if not up.get("photo") or up.get("photo") == "[]":
                            logger.warning(f"VK carousel slide {idx} empty photo upload (attempt {attempt + 1}): {up}")
                            await asyncio.sleep(0.6)
                            continue

                        await asyncio.sleep(0.4)
                        saved = await _vk_call(
                            session,
                            "photos.saveWallPhoto",
                            token,
                            {
                                "group_id": group_id,
                                "photo": up["photo"],
                                "server": up["server"],
                                "hash": up["hash"],
                            },
                        )
                        if isinstance(saved, list) and saved:
                            break
                        await asyncio.sleep(0.6)

                    if isinstance(saved, list) and saved:
                        ph = saved[0]
                        attachments.append(f"photo{ph['owner_id']}_{ph['id']}")
                    else:
                        logger.warning(f"VK carousel slide {idx} failed to save: {saved}")
                except Exception as slide_err:
                    logger.warning(f"VK carousel slide {idx} error: {slide_err}")
                    await asyncio.sleep(0.6)

            if not attachments:
                return {"ok": False, "error": "No slides uploaded to VK"}

            post_resp = await _vk_call(
                session,
                "wall.post",
                token,
                {
                    "owner_id": -group_id,
                    "from_group": 1,
                    "message": vk_caption,
                    "attachments": ",".join(attachments),
                },
            )
            post_id = post_resp.get("post_id")
            logger.info(f"VK carousel cross-posted: {len(attachments)} slides -> wall-{group_id}_{post_id}")
            return {"ok": True, "post_id": post_id, "slides": len(attachments)}
    except Exception as e:
        logger.warning(f"VK carousel cross-post error: {e}")
        return {"ok": False, "error": str(e)}

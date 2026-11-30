#!/usr/bin/env python3
"""Prepare Bloodbath Spanish Mix for an embedded Psych Engine 0.7.3 HTML5 build.

Psych Engine's desktop mod filesystem is not available on HTML5. This script
embeds the mod's data and original audio files in the shared/songs asset
libraries, enables the web OGG asset path, and adds a native Haxe stage
implementation for the chart's south stage.

This is an initial browser port: Lua-only custom events and shader effects that
are not explicitly ported in South.hx will not execute in the HTML5 build.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

SONG = "bloodbath-spanish-mix"
WEEK = "LC"
CHART = f"{SONG}-hard.json"

SOUTH_HX = r'''package states.stages;

import backend.BaseStage;
import objects.BGSprite;
import states.PlayState;
import flixel.FlxSprite;
import flixel.tweens.FlxEase;
import flixel.tweens.FlxTween;
import flixel.util.FlxColor;

/** Native, asset-embedded stage for the Bloodbath Spanish Mix browser build. */
class South extends BaseStage
{
    var sprites:Map<String, BGSprite> = new Map<String, BGSprite>();
    var whiteBg:BGSprite;
    var blackOverlay:BGSprite;
    var blackBar:BGSprite;
    var bg1:BGSprite;
    var bg2:BGSprite;
    var bg3:BGSprite;
    var bg4:BGSprite;
    var anim1:BGSprite;
    var anim2:BGSprite;
    var anim3:BGSprite;
    var anim4:BGSprite;
    var kyleSprite:BGSprite;
    var kyleAltSprite:BGSprite;
    var vignette:BGSprite;
    var funnyEffect:BGSprite;
    // Chart coordinates are optional overrides; otherwise use Psych's live
    // character midpoint/camera-position calculations.
    var cameraDadX:Float = -500;
    var cameraDadY:Float = 100;
    var cameraBfX:Float = 1200;
    var cameraBfY:Float = 150;
    var cameraDadOverride:Bool = false;
    var cameraBfOverride:Bool = false;
    var forcedCameraTarget:String = "";
    var cameraZoomTween:FlxTween;

    function register(tag:String, sprite:BGSprite, hud:Bool = false):BGSprite
    {
        sprite.cameras = hud ? [camHUD] : [camGame];
        sprites.set(tag, sprite);
        add(sprite);
        return sprite;
    }

    function addStill(tag:String, image:String, x:Float, y:Float, hud:Bool = false):BGSprite
    {
        return register(tag, new BGSprite(image, x, y), hud);
    }

    function addAnimated(tag:String, image:String, x:Float, y:Float, scaleX:Float, scaleY:Float,
        prefix:String, fps:Int, loop:Bool, hud:Bool = false):BGSprite
    {
        var sprite = new BGSprite(image, x, y, 1, 1, [prefix], loop);
        sprite.scale.set(scaleX, scaleY);
        // Lua's scaleObject() refreshes the sprite bounds. Without this,
        // HaxeFlixel still culls against the unscaled frame size and the large
        // backgrounds can appear clipped or shifted at the camera edges.
        sprite.updateHitbox();
        var anim = sprite.animation.getByName(prefix);
        if (anim != null) anim.frameRate = fps;
        return register(tag, sprite, hud);
    }

    override function create():Void
    {
        // The source stage opens on a white field, then reveals its animated layers.
        whiteBg = addStill("white", "white", -1700, -500);
        whiteBg.scale.set(3, 2.7);
        whiteBg.updateHitbox();
        whiteBg.alpha = 1;

        bg1 = addAnimated("bg", "bg", -1670, -1140, 2.7, 2.7, "bg a", 17, true);
        bg1.alpha = 0;
        bg2 = addAnimated("bg2", "bg2", -1670, -1340, 2.7, 2.7, "bg2 a", 17, true);
        bg2.alpha = 0;
        bg3 = addAnimated("bg3", "bg3", -1270, -540, 2.8, 2.7, "bg3 a", 17, true);
        bg3.alpha = 0;
        bg4 = addAnimated("bg4", "bg4", -1270, -540, 2.8, 2.7, "bg4 a", 17, true);
        bg4.alpha = 0;

        kyleSprite = addAnimated("kyle", "kyle", 626, 189, 0.9, 0.9, "kenny anim", 25, false);
        kyleSprite.alpha = 1;
        // The chart uses the generic animation key "anim" for this atlas.
        kyleSprite.animation.addByPrefix("anim", "kenny anim", 25, false);
        kyleAltSprite = addAnimated("kyle s", "kyle s", 626, 190, 0.9, 0.9, "idle", 17, true);
        kyleAltSprite.alpha = 0;
        var kyleAltAnim = kyleAltSprite.animation.getByName("idle");
        if (kyleAltAnim != null) kyleAltAnim.frameRate = 17;
        kyleAltSprite.animation.addByPrefix("anim", "anim", 24, false);
        kyleAltSprite.animation.addByPrefix("anim1", "anim", 24, false);

        anim1 = addAnimated("anim1", "anim1", -30, 230, 1.1, 1.1, "anim", 24, false, true);
        anim1.alpha = 0;
        anim1.animation.addByPrefix("idle anim", "idle anim", 17, true);
        anim2 = addAnimated("anim2", "anim2", 750, 270, 1.3, 1.3, "anim", 24, false, true);
        anim2.alpha = 0;
        anim3 = addAnimated("anim3", "anim3", 0, 0, 1, 1, "anim3", 24, false, true);
        anim3.animation.addByPrefix("anim", "anim3", 24, false);
        anim3.alpha = 0;
        anim4 = addAnimated("anim4", "anim4", 40, 40, 0.6, 0.6, "anim4 a", 60, false, true);
        anim4.animation.addByPrefix("anim", "anim4 a", 60, false);
        anim4.alpha = 0;

        vignette = addStill("Vignette", "Vignette", -20, 0, true);
        vignette.alpha = 0;
        funnyEffect = addStill("thefunnyeffect", "thefunnyeffect", 0, 0, true);
        funnyEffect.alpha = 0;
        blackOverlay = addStill("black", "black", 0, 0, true);
        blackOverlay.alpha = 0;
        blackBar = addStill("blackbar", "blackbar", 0, 0, true);
        blackBar.alpha = 0;
    }

    override function stepHit():Void
    {
        switch (curStep)
        {
            case 2:
                setSilhouette(true, 0);
            case 5:
                if (gf != null) gf.alpha = 0;
                // The original Lua stage hides the separate scripted singers
                // here, not the background Kyle props. Hiding the stage props
                // caused the wrong layers to disappear while extra actors stayed
                // visible and overlapped the scene.
                if (PlayState.instance != null)
                {
                    PlayState.instance.setSouthExtraCharacterAlpha("kyle1", 0);
                    PlayState.instance.setSouthExtraCharacterAlpha("kyle c", 0);
                    PlayState.instance.setSouthExtraCharacterAlpha("cledy s", 0);
                }
                if (PlayState.instance != null)
                    PlayState.instance.setSouthExtraCharacterAlpha("craig s", 0);
            case 465:
                if (PlayState.instance != null) PlayState.instance.setSouthBoyfriendSilhouette(false, 0);
                else if (boyfriend != null) boyfriend.color = FlxColor.WHITE;
            case 472:
                if (kyleSprite != null) kyleSprite.alpha = 1;
            case 1115:
                if (anim1 != null) anim1.y = 190;
            case 1145:
                if (anim1 != null) FlxTween.tween(anim1, {x: -1000}, 1, {ease: FlxEase.expoIn});
            case 1157:
                if (anim2 != null) FlxTween.tween(anim2, {x: 2000}, 1, {ease: FlxEase.expoIn});
            case 2344:
                if (boyfriend != null) FlxTween.tween(boyfriend, {x: 1000}, 1, {ease: FlxEase.cubeOut});
        }
    }

    function focusCameraTarget(target:String):Void
    {
        if (PlayState.instance == null || camFollow == null) return;
        switch (target)
        {
            case "bf" | "boyfriend":
                if (cameraBfOverride) camFollow.setPosition(cameraBfX, cameraBfY);
                else PlayState.instance.moveCamera(false);
            case "dad" | "opponent":
                if (cameraDadOverride) camFollow.setPosition(cameraDadX, cameraDadY);
                else PlayState.instance.moveCamera(true);
            case "gf" | "girlfriend":
                if (gf != null)
                {
                    var midpoint = gf.getMidpoint();
                    camFollow.setPosition(midpoint.x, midpoint.y);
                    camFollow.x += gf.cameraPosition[0];
                    camFollow.y += gf.cameraPosition[1];
                    var offsets = PlayState.instance.girlfriendCameraOffset;
                    if (offsets != null && offsets.length > 1)
                    {
                        camFollow.x += offsets[0];
                        camFollow.y += offsets[1];
                    }
                }
        }
    }

    // The source acamera_target.lua calls cameraSetTarget on every frame
    // while bf/dad/gf is selected. BaseStage objects are not PlayState members,
    // so PlayState's normal member update does not update this stage for us.
    override function update(elapsed:Float):Void
    {
        super.update(elapsed);
        if (forcedCameraTarget.length > 0)
            focusCameraTarget(forcedCameraTarget);
    }

    override function sectionHit():Void
    {
        if (camFollow == null || PlayState.instance == null || PlayState.SONG == null
            || PlayState.SONG.notes == null || curSection < 0
            || curSection >= PlayState.SONG.notes.length) return;

        // The source event keeps the last valid character target active.
        if (forcedCameraTarget.length > 0)
        {
            focusCameraTarget(forcedCameraTarget);
            return;
        }

        var section = PlayState.SONG.notes[curSection];
        if (section == null) return;
        if (section.gfSection)
            focusCameraTarget("gf");
        else if (section.mustHitSection)
        {
            if (cameraBfOverride) camFollow.setPosition(cameraBfX, cameraBfY);
            else PlayState.instance.moveCamera(false);
        }
        else
        {
            if (cameraDadOverride) camFollow.setPosition(cameraDadX, cameraDadY);
            else PlayState.instance.moveCamera(true);
        }
    }

    function fadeSprite(tag:String, target:Float, duration:Float):Void
    {
        var sprite = sprites.get(tag);
        if (sprite == null) return;
        if (Math.isNaN(target)) target = 0;
        if (target < 0) target = 0;
        if (target > 1) target = 1;
        if (Math.isNaN(duration) || duration < 0) duration = 0;
        FlxTween.cancelTweensOf(sprite, ["alpha"]);
        if (target > 0.01) sprite.visible = true;
        if (duration <= 0)
        {
            sprite.alpha = target;
            sprite.visible = target > 0.01;
        }
        else FlxTween.tween(sprite, {alpha: target}, duration, {
            ease: FlxEase.linear,
            onComplete: function(_:FlxTween) {
                sprite.visible = target > 0.01;
            }
        });
    }

    function setSilhouette(enabled:Bool, duration:Float):Void
    {
        var target = enabled ? FlxColor.BLACK : FlxColor.WHITE;
        if (PlayState.instance != null)
            PlayState.instance.setSouthSilhouette(enabled, duration);
        else
        {
            if (boyfriend != null) tweenCharacterColor(boyfriend, target, duration);
            if (dad != null) tweenCharacterColor(dad, target, duration);
            if (gf != null) tweenCharacterColor(gf, target, duration);
        }
        // Keep the actual Kyle silhouette prop drawable when the silhouette
        // transition starts. Later chart alpha events remain free to hide it.
        if (enabled && kyleSprite != null)
        {
            kyleSprite.visible = true;
            kyleSprite.alpha = 1;
        }
        // These are the separate Kyle sprites drawn directly by the South stage.
        if (kyleSprite != null) tweenCharacterColor(kyleSprite, target, duration);
        if (kyleAltSprite != null) tweenCharacterColor(kyleAltSprite, target, duration);
    }

    function tweenCharacterColor(character:FlxSprite, target:FlxColor, duration:Float):Void
    {
        // Cancel only a previous color tween; keep movement and alpha tweens intact.
        FlxTween.cancelTweensOf(character, ["color"]);
        if (duration <= 0) character.color = target;
        else FlxTween.color(character, duration, character.color, target, {ease: FlxEase.linear});
    }

    override function eventCalled(eventName:String, value1:String, value2:String,
        flValue1:Null<Float>, flValue2:Null<Float>, strumTime:Float):Void
    {
        var n1 = Std.parseFloat(value1);
        var n2 = Std.parseFloat(value2);
        switch (eventName)
        {
            case "afadein":
                var fadeInDuration = Math.isNaN(n2) ? 0 : n2;
                var handledByCharacterIn = PlayState.instance != null
                    && PlayState.instance.setSouthExtraCharacterAlpha(value1, 1, fadeInDuration);
                if (!handledByCharacterIn) fadeSprite(value1, 1, fadeInDuration);
            case "afadeout":
                var fadeOutDuration = Math.isNaN(n2) ? 0 : n2;
                var handledByCharacterOut = PlayState.instance != null
                    && PlayState.instance.setSouthExtraCharacterAlpha(value1, 0, fadeOutDuration);
                if (!handledByCharacterOut) fadeSprite(value1, 0, fadeOutDuration);
            case "badapplelol":
                var duration = Math.isNaN(n2) ? 0 : n2;
                if (value1.toLowerCase() == "a")
                {
                    fadeSprite("white", 1, duration);
                    setSilhouette(true, duration);
                }
                else if (value1.toLowerCase() == "b")
                {
                    fadeSprite("white", 0, duration);
                    setSilhouette(false, duration);
                    fadeSprite("black", 0, 0);
                }
            case "aofisetiBF" | "aofisetiBF-fest":
                if (!Math.isNaN(n1)) cameraBfX = n1;
                if (!Math.isNaN(n2)) cameraBfY = n2;
                if (!Math.isNaN(n1) && !Math.isNaN(n2)) cameraBfOverride = true;
                if (eventName.toLowerCase() == "aofisetibf-fest" && cameraBfOverride)
                {
                    camFollow.setPosition(cameraBfX, cameraBfY);
                    if (camGame != null) camGame.scroll.set(cameraBfX, cameraBfY);
                }
            case "aofisetiDad" | "aofisetiDad-fest":
                if (!Math.isNaN(n1)) cameraDadX = n1;
                if (!Math.isNaN(n2)) cameraDadY = n2;
                if (!Math.isNaN(n1) && !Math.isNaN(n2)) cameraDadOverride = true;
                if (eventName.toLowerCase() == "aofisetidad-fest" && cameraDadOverride)
                {
                    camFollow.setPosition(cameraDadX, cameraDadY);
                    if (camGame != null) camGame.scroll.set(cameraDadX, cameraDadY);
                }
            case "acamera_target":
                var target = value1 == null ? "" : value1.toLowerCase().trim();
                var requestedSpeed = Std.parseFloat(value2);
                // The original Lua event writes cameraSpeed directly. The chart
                // deliberately uses 1000 for instant transitions as well as
                // fractional values for slower tracking.
                if (PlayState.instance != null && !Math.isNaN(requestedSpeed)
                    && requestedSpeed > 0)
                    PlayState.instance.cameraSpeed = requestedSpeed;

                // "sh" returns control to normal section-based camera movement.
                // Do not keep following the previous character after this event.
                forcedCameraTarget = "";
                switch (target)
                {
                    case "bf" | "boyfriend":
                        forcedCameraTarget = "bf";
                    case "dad" | "opponent":
                        forcedCameraTarget = "dad";
                    case "gf" | "girlfriend":
                        forcedCameraTarget = "gf";
                }
                if (forcedCameraTarget.length > 0)
                    focusCameraTarget(forcedCameraTarget);
            case "aCamaraZoom" | "aCamaraZoom1" | "aCamaraZoom3":
                if (!Math.isNaN(n1) && n1 > 0 && n1 <= 4)
                {
                    if (cameraZoomTween != null) cameraZoomTween.cancel();
                    if (Math.isNaN(n2) || n2 <= 0)
                    {
                        defaultCamZoom = n1;
                    }
                    else
                    {
                        cameraZoomTween = FlxTween.num(defaultCamZoom, n1, n2,
                            {ease: eventName == "aCamaraZoom1" ? FlxEase.expoOut : FlxEase.sineInOut},
                            function(value:Float) defaultCamZoom = value);
                    }
                }
            case "aFlash Camera(red)":
                var duration = Math.isNaN(n1) || n1 <= 0 ? 0.5 : n1;
                camGame.flash(FlxColor.RED, duration);
            case "Flash Camera":
                var duration = Math.isNaN(n1) || n1 <= 0 ? 0.5 : n1;
                camGame.flash(FlxColor.WHITE, duration);
            case "aCameraFlashBlack" | "aCameraFlashBlackIntro" | "FadeScreenOut":
                // Use a short camera flash, never leave a permanent black cover.
                var duration = Math.isNaN(n1) || n1 <= 0 ? 0.35 : n1;
                if (duration > 1.5) duration = 1.5;
                camGame.flash(FlxColor.BLACK, duration);
            case "aObject Play Animation":
                var sprite = sprites.get(value1);
                if (sprite != null && value2.length > 0) sprite.animation.play(value2, true);
            case "aCinematics (Still Strum)":
                fadeSprite("blackbar", value1.toLowerCase() == "off" ? 0 : 1,
                    Math.isNaN(n2) ? 0.2 : n2);
            case "BF Fade":
                if (boyfriend != null) tweenCharacterAlpha(boyfriend, n1, n2);
            case "GF Fade":
                if (gf != null) tweenCharacterAlpha(gf, n1, n2);
            case "Opponent Fade":
                if (dad != null) tweenCharacterAlpha(dad, n1, n2);
            case "aDarkness":
                fadeSprite("black", Math.isNaN(n1) ? 1 : n1, Math.isNaN(n2) ? 0 : n2);
            case "Set Property":
                var parts = value1.split(".");
                if (parts.length == 2 && parts[1] == "alpha")
                {
                    var alphaValue = Math.isNaN(n2) ? 0 : n2;
                    var handledByCharacter = PlayState.instance != null
                        && PlayState.instance.setSouthExtraCharacterAlpha(parts[0], alphaValue);
                    if (!handledByCharacter) fadeSprite(parts[0], alphaValue, 0);
                }
            case "Play Animation":
                if (value1 == "1" && anim1 != null) anim1.animation.play("anim", true);
                if (value1 == "2" && anim2 != null) anim2.animation.play("anim", true);
                if (value1 == "3" && anim3 != null) anim3.animation.play("anim3", true);
                if (value1 == "4" && anim4 != null) anim4.animation.play("anim4 a", true);
        }
    }

    function tweenCharacterAlpha(character:FlxSprite, target:Float, duration:Float):Void
    {
        if (Math.isNaN(target)) target = 1;
        if (target < 0) target = 0;
        if (target > 1) target = 1;
        if (Math.isNaN(duration) || duration <= 0) character.alpha = target;
        else FlxTween.tween(character, {alpha: target}, duration, {ease: FlxEase.linear});
    }
}
'''


def safe_extract(zip_path: Path, destination: Path) -> None:
    """Extract a ZIP while rejecting paths that escape the destination."""
    destination_resolved = destination.resolve()
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if target != destination_resolved and destination_resolved not in target.parents:
                raise RuntimeError(f"Unsafe path in source archive: {member.filename}")
        archive.extractall(destination)


def find_mod_root(package: Path) -> Path:
    expected_chart = Path("data") / SONG / CHART
    candidates = [package] if package.is_dir() else []
    candidates.extend(p.parent for p in package.rglob("pack.json"))
    for candidate in candidates:
        if (candidate / expected_chart).is_file() and (candidate / "stages" / "south.json").is_file():
            return candidate
    raise FileNotFoundError(
        f"Could not locate the supplied mod folder containing {expected_chart} and stages/south.json"
    )


def copy_tree(source: Path, destination: Path, ignore=None) -> int:
    if not source.is_dir():
        return 0
    shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)
    return sum(1 for path in destination.rglob("*") if path.is_file())


def ignore_duplicate_nested_images(directory: str, names: list[str]) -> set[str]:
    # The package repeats much of images/ inside images/characters/images/.
    if Path(directory).name == "characters" and "images" in names:
        return {"images"}
    return set()


def copy_audio_folder(source: Path, destination: Path) -> int:
    """Recursively copy browser-decodable MP3/OGG audio, preserving subfolders."""
    if not source.is_dir():
        return 0
    destination.mkdir(parents=True, exist_ok=True)
    count = 0
    for audio in sorted(source.rglob("*")):
        if not audio.is_file() or audio.suffix.lower() not in {".ogg", ".mp3"}:
            continue
        target = destination / audio.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(audio, target)
        count += 1
    return count


def find_case_insensitive_file(root: Path, relative: Path) -> Path | None:
    """Find an asset by path while respecting the build's case-sensitive filesystem."""
    current = root
    for part in relative.parts:
        if not current.is_dir():
            return None
        match = next((item for item in current.iterdir() if item.name.casefold() == part.casefold()), None)
        if match is None:
            return None
        current = match
    return current if current.is_file() else None


def ensure_exact_case_file(root: Path, relative: Path) -> Path | None:
    """Create an exact-case alias if a referenced source file differs only by case."""
    target = root / relative
    if target.is_file():
        return target
    source = find_case_insensitive_file(root, relative)
    if source is None:
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != target.resolve():
        shutil.copy2(source, target)
    return target


def chart_note_type_names(song_data: dict[str, object]) -> set[str]:
    """Collect chart note-type labels so their optional config paths are embedded."""
    result: set[str] = set()
    for section in song_data.get("notes", []):
        if not isinstance(section, dict):
            continue
        for note in section.get("sectionNotes", []):
            if isinstance(note, list) and len(note) > 3 and isinstance(note[3], str) and note[3].strip():
                result.add(note[3].strip())
    return result


def chart_character_ids(song_data: dict[str, object]) -> set[str]:
    """Collect initial and event-switched character IDs from the playable chart."""
    result = {
        str(song_data.get(key))
        for key in ("player1", "player2", "gfVersion")
        if isinstance(song_data.get(key), str) and song_data.get(key)
    }
    for event_group in song_data.get("events", []):
        if not isinstance(event_group, list) or len(event_group) < 2 or not isinstance(event_group[1], list):
            continue
        for event in event_group[1]:
            if (isinstance(event, list) and len(event) > 2
                    and str(event[0]).strip().lower() == "change character"
                    and isinstance(event[2], str) and event[2]):
                result.add(event[2])
    return result


def validate_character_asset(shared: Path, character_id: str) -> list[str]:
    """Validate a chart-used character definition, texture, and atlas descriptor."""
    character_file = ensure_exact_case_file(shared, Path("characters") / f"{character_id}.json")
    if character_file is None:
        raise FileNotFoundError(
            f"Chart uses character '{character_id}', but characters/{character_id}.json is missing."
        )
    try:
        definition = json.loads(character_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read character definition {character_file}: {exc}") from exc

    image_id = definition.get("image") if isinstance(definition, dict) else None
    if not isinstance(image_id, str) or not image_id:
        raise RuntimeError(f"Character '{character_id}' has no image field in {character_file}.")
    image_id = image_id.removesuffix(".png")
    image_root = shared / "images"
    required = [character_file.relative_to(shared.parent.parent).as_posix()]

    animation_json = ensure_exact_case_file(image_root, Path(image_id) / "Animation.json")
    if animation_json is not None:
        animation_folder = image_root / image_id
        sprite_maps = sorted(animation_folder.glob("spritemap*.png"))
        if not sprite_maps:
            raise FileNotFoundError(
                f"Animate character '{character_id}' has Animation.json but no spritemap*.png."
            )
        required.append(animation_json.relative_to(shared.parent.parent).as_posix())
        required.extend(path.relative_to(shared.parent.parent).as_posix() for path in sprite_maps)
        return required

    image_file = ensure_exact_case_file(image_root, Path(f"{image_id}.png"))
    if image_file is None:
        raise FileNotFoundError(
            f"Chart character '{character_id}' refers to missing image images/{image_id}.png."
        )
    atlas_file = None
    for extension in (".xml", ".txt", ".json"):
        atlas_file = ensure_exact_case_file(image_root, Path(f"{image_id}{extension}"))
        if atlas_file is not None:
            break
    if atlas_file is None:
        raise FileNotFoundError(
            f"Chart character '{character_id}' has images/{image_id}.png but no XML/TXT/JSON atlas descriptor."
        )
    required.extend([
        image_file.relative_to(shared.parent.parent).as_posix(),
        atlas_file.relative_to(shared.parent.parent).as_posix(),
    ])
    return required


def validate_south_stage_assets(shared: Path) -> list[str]:
    """Check every PNG and Sparrow XML directly loaded by the native South stage."""
    static_images = ("white", "Vignette", "thefunnyeffect", "black", "blackbar")
    animated_images = ("bg", "bg2", "bg3", "bg4", "kyle", "kyle s", "anim1", "anim2", "anim3", "anim4")
    required: list[str] = []
    image_root = shared / "images"
    for image in static_images:
        path = ensure_exact_case_file(image_root, Path(f"{image}.png"))
        if path is None:
            raise FileNotFoundError(f"South stage is missing images/{image}.png.")
        required.append(path.relative_to(shared.parent.parent).as_posix())
    for image in animated_images:
        png = ensure_exact_case_file(image_root, Path(f"{image}.png"))
        xml = ensure_exact_case_file(image_root, Path(f"{image}.xml"))
        if png is None or xml is None:
            missing = f"images/{image}.png" if png is None else f"images/{image}.xml"
            raise FileNotFoundError(f"South stage animation is missing {missing}.")
        required.extend([
            png.relative_to(shared.parent.parent).as_posix(),
            xml.relative_to(shared.parent.parent).as_posix(),
        ])
    return required


def collect_asset_paths(engine: Path) -> dict[str, list[str]]:
    """List files expected in the compiled default and songs asset manifests."""
    roots = {
        "default": (engine / "assets" / "shared", engine / "assets" / "fonts"),
        "songs": (engine / "assets" / "songs",),
    }
    result: dict[str, list[str]] = {}
    for manifest_name, folders in roots.items():
        paths: list[str] = []
        for folder in folders:
            if folder.is_dir():
                paths.extend(
                    path.relative_to(engine).as_posix()
                    for path in folder.rglob("*") if path.is_file()
                )
        result[manifest_name] = sorted(set(paths))
    return result


def patch_html5_platform_features(engine: Path) -> None:
    """Remove desktop-only Discord RPC from the JavaScript target."""
    project_file = engine / "Project.xml"
    project = project_file.read_text(encoding="utf-8")
    old_define = '<define name="DISCORD_ALLOWED" />'
    new_define = '<define name="DISCORD_ALLOWED" if="desktop" />'
    if old_define in project:
        project = project.replace(old_define, new_define, 1)

    # The supplied mod stores its instrumental and sound effects as OGG.
    # Include OGG files only in the shared and songs web libraries. Keep the
    # exclusions for week_assets and optional secrets unchanged.
    audio_asset_rules = (
        (
            '<assets path="assets/shared"        exclude="*.ogg" if="web"/>',
            '<assets path="assets/shared"        if="web"/>',
        ),
        (
            '<assets path="assets/songs"         library="songs"         exclude="*.ogg" if="web"/>',
            '<assets path="assets/songs"         library="songs"         if="web"/>',
        ),
    )
    for original_rule, web_rule in audio_asset_rules:
        if original_rule in project:
            if project.count(original_rule) != 1:
                raise RuntimeError(f"Expected one asset rule: {original_rule}")
            project = project.replace(original_rule, web_rule, 1)
        elif web_rule not in project:
            raise RuntimeError(f"Could not locate an expected shared/songs web asset rule: {original_rule}")

    if project != project_file.read_text(encoding="utf-8"):
        project_file.write_text(project, encoding="utf-8")
    if new_define not in project:
        raise RuntimeError("Could not find the Discord feature define in Project.xml.")

    discord_file = engine / "source" / "backend" / "Discord.hx"
    if not discord_file.is_file():
        raise FileNotFoundError(f"Psych Engine Discord source is missing: {discord_file}")
    original = discord_file.read_text(encoding="utf-8")
    marker = "// HTML5 Discord RPC stub"
    if marker not in original:
        # Discord.hx imports hxdiscord_rpc and cpp pointer/thread APIs at file
        # scope. Merely setting DISCORD_ALLOWED off does not make those imports
        # safe on JS, so provide a no-op implementation for the html5 target.
        stub = """#if html5
package backend;

// HTML5 Discord RPC stub. The original implementation requires C++ and desktop threads.
class DiscordClient
{
    public static var isInitialized:Bool = false;
    public static var clientID:String = "863222024192262205";
    public static function check():Void {}
    public static function prepare():Void {}
    public static function shutdown():Void { isInitialized = false; }
    public static function initialize():Void {}
    public static function changePresence(?details:String = "In the Menus", ?state:Null<String>, ?smallImageKey:String, ?hasStartTimestamp:Bool, ?endTimestamp:Float):Void {}
    public static function updatePresence():Void {}
    public static function resetClientID():Void {}
    public static function loadModRPC():Void {}
    public static function addLuaCallbacks(lua:Dynamic):Void {}
}
#else
"""
        discord_file.write_text(stub + original.rstrip() + chr(10) + "#end" + chr(10), encoding="utf-8")


def patch_html5_ogg_fallback(engine: Path) -> None:
    """Resolve original OGG files when an HTML5 MP3 asset is not present."""
    paths_file = engine / "source" / "backend" / "Paths.hx"
    source = paths_file.read_text(encoding="utf-8")
    fallback_marker = "// HTML5 OGG fallback"
    if fallback_marker in source:
        return

    old = """\t\tvar gottenPath:String = '$key.$SOUND_EXT';
\t\tif(path != null) gottenPath = '$path/$gottenPath';
\t\tgottenPath = getPath(gottenPath, SOUND, library);
\t\tgottenPath = gottenPath.substring(gottenPath.indexOf(':') + 1, gottenPath.length);
\t\t// trace(gottenPath);
\t\tif(!currentTrackedSounds.exists(gottenPath))
\t\t{
\t\t\tvar retKey:String = (path != null) ? '$path/$key' : key;
\t\t\tretKey = ((path == 'songs') ? 'songs:' : '') + getPath('$retKey.$SOUND_EXT', SOUND, library);
\t\t\tif(OpenFlAssets.exists(retKey, SOUND))
\t\t\t{
\t\t\t\tcurrentTrackedSounds.set(gottenPath, OpenFlAssets.getSound(retKey));
\t\t\t\t//trace('precached vanilla sound: $retKey');
\t\t\t}
\t\t}
"""
    new = """\t\tvar assetPath:String = (path != null) ? '$path/$key' : key;
\t\tvar gottenPath:String = getPath('$assetPath.$SOUND_EXT', SOUND, library);
\t\tgottenPath = gottenPath.substring(gottenPath.indexOf(':') + 1, gottenPath.length);
\t\tvar retKey:String = ((path == 'songs') ? 'songs:' : '') + getPath('$assetPath.$SOUND_EXT', SOUND, library);
\t\t#if html5
\t\t// HTML5 OGG fallback: preserve MP3 preference but load original OGG when
\t\t// the mod does not ship a browser-specific MP3.
\t\tif(!OpenFlAssets.exists(retKey, SOUND))
\t\t{
\t\t\tvar oggPath:String = getPath('$assetPath.ogg', SOUND, library);
\t\t\tvar oggKey:String = ((path == 'songs') ? 'songs:' : '') + oggPath;
\t\t\tif(OpenFlAssets.exists(oggKey, SOUND))
\t\t\t{
\t\t\t\tgottenPath = oggPath.substring(oggPath.indexOf(':') + 1, oggPath.length);
\t\t\t\tretKey = oggKey;
\t\t\t}
\t\t}
\t\t#end
\t\tif(!currentTrackedSounds.exists(gottenPath))
\t\t{
\t\t\tif(OpenFlAssets.exists(retKey, SOUND))
\t\t\t{
\t\t\t\tcurrentTrackedSounds.set(gottenPath, OpenFlAssets.getSound(retKey));
\t\t\t\t//trace('precached vanilla sound: $retKey');
\t\t\t}
\t\t}
"""
    if source.count(old) != 1:
        raise RuntimeError("Cannot locate the unique Paths.returnSound audio asset lookup block.")
    source = source.replace(old, new, 1)
    paths_file.write_text(source, encoding="utf-8")


def patch_html5_animate_io(engine: Path) -> None:
    """Use embedded OpenFL text assets instead of desktop filesystem reads on JS."""
    paths_file = engine / "source" / "backend" / "Paths.hx"
    paths_source = paths_file.read_text(encoding="utf-8")
    paths_marker = "OpenFlAssets.getText(Std.string(spriteJson))"
    if paths_marker not in paths_source:
        sprite_old = "spriteJson = File.getContent(spriteJson);"
        animation_old = "animationJson = File.getContent(animationJson);"
        if paths_source.count(sprite_old) != 1 or paths_source.count(animation_old) != 1:
            raise RuntimeError("Cannot locate both FlxAnimate JSON reads in backend/Paths.hx.")
        paths_source = paths_source.replace(
            sprite_old,
            """#if sys
\t\t\tspriteJson = File.getContent(spriteJson);
\t\t#else
\t\t\tspriteJson = OpenFlAssets.getText(Std.string(spriteJson));
\t\t#end""",
            1,
        )
        paths_source = paths_source.replace(
            animation_old,
            """#if sys
\t\t\tanimationJson = File.getContent(animationJson);
\t\t#else
\t\t\tanimationJson = OpenFlAssets.getText(Std.string(animationJson));
\t\t#end""",
            1,
        )
        paths_file.write_text(paths_source, encoding="utf-8")

    # Patch the exact FlxAnimate dependency selected by Haxelib. The dev
    # branch already handles HTML5 for ZIP and atlas-folder reads, but its
    # loadAtlasEx JSON/XML branches still call sys.io.File unconditionally.
    haxelib_path = subprocess.run(
        ["haxelib", "path", "flxanimate"],
        check=True,
        text=True,
        capture_output=True,
    ).stdout
    library_root = None
    for raw_line in haxelib_path.splitlines():
        candidate_text = raw_line.strip()
        if candidate_text.startswith("-cp "):
            candidate_text = candidate_text[4:].strip()
        if candidate_text and not candidate_text.startswith("-"):
            candidate = Path(candidate_text)
            if candidate.is_dir():
                library_root = candidate
                break
    if library_root is None:
        raise RuntimeError("Could not resolve the installed flxanimate Haxelib source path.")

    animate_file = library_root / "flxanimate" / "FlxAnimate.hx"
    if not animate_file.is_file():
        raise FileNotFoundError(f"FlxAnimate source file is missing: {animate_file}")
    animate_source = animate_file.read_text(encoding="utf-8")
    if "Assets.getText(Std.string(myJson))" not in animate_source:
        old_json = "if(trimmed == '.json') myJson = sys.io.File.getContent(myJson); //is a path"
        new_json = """if(trimmed == '.json') //is a path
\t\t\t{
\t\t\t\t#if sys
\t\t\t\tmyJson = sys.io.File.getContent(myJson);
\t\t\t\t#else
\t\t\t\tmyJson = Assets.getText(Std.string(myJson));
\t\t\t\t#end
\t\t\t}"""
        old_data = "myData = sys.io.File.getContent(pathOrStr);"
        new_data = """#if sys
\t\t\tmyData = sys.io.File.getContent(pathOrStr);
\t\t\t#else
\t\t\tmyData = Assets.getText(pathOrStr);
\t\t\t#end"""
        if animate_source.count(old_json) != 1 or animate_source.count(old_data) != 2:
            raise RuntimeError("Unexpected FlxAnimate loadAtlasEx file-I/O source; refusing an unsafe patch.")
        animate_source = animate_source.replace(old_json, new_json, 1)
        animate_source = animate_source.replace(old_data, new_data)
        animate_file.write_text(animate_source, encoding="utf-8")


    renderer_file = library_root / "flxanimate" / "display" / "FlxAnimateFilterRenderer.hx"
    if not renderer_file.is_file():
        raise FileNotFoundError(f"FlxAnimate filter renderer is missing: {renderer_file}")
    renderer_source = renderer_file.read_text(encoding="utf-8")
    import_marker = "import lime.graphics.cairo.Cairo;"
    import_line = "import lime._internal.graphics.ImageCanvasUtil;"
    if import_line not in renderer_source:
        if renderer_source.count(import_marker) != 1:
            raise RuntimeError("Cannot locate the Lime Cairo import in FlxAnimateFilterRenderer.hx.")
        renderer_source = renderer_source.replace(import_marker, import_line + "\n" + import_marker, 1)
    access_line = "@:access(lime.graphics.ImageBuffer)"
    class_marker = "class FlxAnimateFilterRenderer"
    if access_line not in renderer_source:
        if renderer_source.count(class_marker) != 1:
            raise RuntimeError("Cannot locate FlxAnimateFilterRenderer class declaration.")
        renderer_source = renderer_source.replace(class_marker, access_line + "\n" + class_marker, 1)
    renderer_file.write_text(renderer_source, encoding="utf-8")


def patch_html5_engine_source(engine: Path) -> None:
    """Guard desktop-only source operations and fix APIs used by this build."""
    editor_file = engine / "source" / "states" / "editors" / "CharacterEditorState.hx"
    editor_source = editor_file.read_text(encoding="utf-8")
    scan_line = "\t\tvar foldersToCheck:Array<String> = Mods.directoriesWithFile(Paths.getSharedPath(), 'characters/');"
    guarded_scan_line = "\t\t#if sys\n" + scan_line
    if scan_line in editor_source and guarded_scan_line not in editor_source:
        if editor_source.count(scan_line) != 1:
            raise RuntimeError("Cannot locate a unique CharacterEditorState character-folder scan.")
        editor_source = editor_source.replace(scan_line, guarded_scan_line, 1)
        end = "\t\t\t\t}\n\n\t\tif(characterList.length < 1)"
        if editor_source.count(end) != 1:
            raise RuntimeError("Cannot locate end of CharacterEditorState character-folder scan.")
        editor_source = editor_source.replace(
            end,
            "\t\t\t\t}\n\t\t#end\n\n\t\tif(characterList.length < 1)",
            1,
        )
        editor_file.write_text(editor_source, encoding="utf-8")
    elif guarded_scan_line not in editor_source:
        raise RuntimeError("CharacterEditorState folder scan is missing or was unexpectedly changed.")

    cool_file = engine / "source" / "backend" / "CoolUtil.hx"
    cool_source = cool_file.read_text(encoding="utf-8")
    if "FlxG.error(" in cool_source:
        cool_source = cool_source.replace("FlxG.error(", "FlxG.log.error(")
        cool_file.write_text(cool_source, encoding="utf-8")

    # Make the in-repo Options class explicit. This prevents global imports
    # from resolving Option to an unrelated UI class with a defaultSelected
    # boolean constructor parameter.
    for filename in ("GraphicsSettingsSubState.hx", "VisualsUISubState.hx", "GameplaySettingsSubState.hx"):
        option_file = engine / "source" / "options" / filename
        option_source = option_file.read_text(encoding="utf-8")
        option_source = option_source.replace("var option:Option =", "var option:options.Option =")
        option_source = option_source.replace("new Option(", "new options.Option(")
        option_file.write_text(option_source, encoding="utf-8")


def patch_html5_week_loading(engine: Path) -> None:
    """Register the embedded week and guarantee valid LC metadata on HTML5."""
    week_file = engine / "source" / "backend" / "WeekData.hx"
    source = week_file.read_text(encoding="utf-8")
    original = "\t\tvar sexList:Array<String> = CoolUtil.coolTextFile(Paths.getSharedPath('weeks/weekList.txt'));"
    replacement = """\t\t#if html5
\t\tvar sexList:Array<String> = ["LC"];
\t\t#else
\t\tvar sexList:Array<String> = CoolUtil.coolTextFile(Paths.getSharedPath('weeks/weekList.txt'));
\t\t#end"""
    if 'var sexList:Array<String> = ["LC"];' not in source:
        if source.count(original) != 1:
            raise RuntimeError("Cannot locate the Psych Engine week-list load statement.")
        source = source.replace(original, replacement, 1)

    # Some deployed packages have deserialized the LC week with null optional
    # fields even though the preparation step normalizes the JSON. Keep the
    # browser menu data valid at the engine boundary, and provide the one real
    # chart entry if songs is absent so Freeplay remains playable.
    constructor_marker = "\t\tthis.fileName = fileName;"
    constructor_replacement = """\t\tthis.fileName = fileName;
\t\t#if html5
\t\t// HTML5 Bloodbath LC week defaults: never leave menu arrays null.
\t\tif (fileName == "LC")
\t\t{
\t\t\tif (songs == null || songs.length == 0)
\t\t\t\tsongs = [["Bloodbath Spanish Mix", "bf", [146, 113, 253]]];
\t\t\tif (weekBefore == null) weekBefore = "";
\t\t\tif (weekCharacters == null || weekCharacters.length < 3)
\t\t\t\tweekCharacters = ["dad", "bf", "gf"];
\t\t\tif (weekName == null || weekName.length == 0) weekName = "Bloodbath Spanish Mix";
\t\t\tif (storyName == null || storyName.length == 0) storyName = "Bloodbath Spanish Mix";
\t\t\tif (freeplayColor == null || freeplayColor.length < 3) freeplayColor = [146, 113, 253];
\t\t\tif (weekBackground == null) weekBackground = "LC";
\t\t}
\t\t#end"""
    if "HTML5 Bloodbath LC week defaults" not in source:
        if source.count(constructor_marker) != 1:
            raise RuntimeError("Cannot locate the unique WeekData constructor assignment.")
        source = source.replace(constructor_marker, constructor_replacement, 1)
    week_file.write_text(source, encoding="utf-8")

def patch_html5_menu_guards(engine: Path) -> None:
    """Show actionable diagnostics instead of crashing on an empty HTML5 menu."""
    story_file = engine / "source" / "states" / "StoryMenuState.hx"
    story = story_file.read_text(encoding="utf-8")
    story_marker = "\t\tWeekData.setDirectoryFromWeek(loadedWeeks[0]);"
    story_guard = """\t\tif (loadedWeeks.length < 1)
\t\t{
\t\t\tvar message = new FlxText(0, 0, FlxG.width, "No Story Mode week was loaded. Check the embedded LC week data.", 24);
\t\t\tmessage.setFormat(Paths.font("vcr.ttf"), 24, FlxColor.WHITE, CENTER, FlxTextBorderStyle.OUTLINE, FlxColor.BLACK);
\t\t\tmessage.screenCenter();
\t\t\tadd(message);
\t\t\tsuper.create();
\t\t\treturn;
\t\t}

"""
    if "No Story Mode week was loaded." not in story:
        if story.count(story_marker) != 1:
            raise RuntimeError("Cannot locate the StoryMenuState initial week access.")
        story = story.replace(story_marker, story_guard + story_marker, 1)
        story_file.write_text(story, encoding="utf-8")

    freeplay_file = engine / "source" / "states" / "FreeplayState.hx"
    freeplay = freeplay_file.read_text(encoding="utf-8")
    week_entry = "\t\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(WeekData.weeksList[i]);"
    safe_week_entry = """\t\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(WeekData.weeksList[i]);
\t\t\tif (leWeek == null || leWeek.songs == null) continue;"""
    if "if (leWeek == null || leWeek.songs == null) continue;" not in freeplay:
        if freeplay.count(week_entry) != 1:
            raise RuntimeError("Cannot locate FreeplayState's week metadata lookup.")
        freeplay = freeplay.replace(week_entry, safe_week_entry, 1)
    freeplay_marker = "\t\tMods.loadTopMod();"
    freeplay_guard = """\t\tif (songs.length < 1)
\t\t{
\t\t\tvar message = new FlxText(0, 0, FlxG.width, "No Freeplay songs were loaded from the embedded LC week.", 24);
\t\t\tmessage.setFormat(Paths.font("vcr.ttf"), 24, FlxColor.WHITE, CENTER, FlxTextBorderStyle.OUTLINE, FlxColor.BLACK);
\t\t\tmessage.screenCenter();
\t\t\tadd(message);
\t\t\tsuper.create();
\t\t\treturn;
\t\t}

"""
    if "No Freeplay songs were loaded" not in freeplay:
        if freeplay.count(freeplay_marker) != 1:
            raise RuntimeError("Cannot locate the FreeplayState song-list completion point.")
        freeplay = freeplay.replace(freeplay_marker, freeplay_guard + freeplay_marker, 1)
        freeplay_file.write_text(freeplay, encoding="utf-8")


    # The upstream menu implementations assume weekBefore is always a string.
    # Some mod week files deserialize an omitted/null value as null, which makes
    # weekBefore.length throw in HTML5. Treat a null/empty prerequisite as no
    # prerequisite, and skip an unexpectedly missing week instead of crashing.
    lock_patches = (
        (
            "StoryMenuState.hx",
            """\tfunction weekIsLocked(name:String):Bool {
\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(name);
\t\treturn (!leWeek.startUnlocked && leWeek.weekBefore.length > 0 && (!weekCompleted.exists(leWeek.weekBefore) || !weekCompleted.get(leWeek.weekBefore)));
\t}""",
            """\tfunction weekIsLocked(name:String):Bool {
\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(name);
\t\tif (leWeek == null) return true;
\t\tvar weekBefore:String = leWeek.weekBefore;
\t\tif (leWeek.startUnlocked || weekBefore == null || weekBefore.length == 0) return false;
\t\treturn (!weekCompleted.exists(weekBefore) || !weekCompleted.get(weekBefore));
\t}""",
        ),
        (
            "FreeplayState.hx",
            """\tfunction weekIsLocked(name:String):Bool {
\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(name);
\t\treturn (!leWeek.startUnlocked && leWeek.weekBefore.length > 0 && (!StoryMenuState.weekCompleted.exists(leWeek.weekBefore) || !StoryMenuState.weekCompleted.get(leWeek.weekBefore)));
\t}""",
            """\tfunction weekIsLocked(name:String):Bool {
\t\tvar leWeek:WeekData = WeekData.weeksLoaded.get(name);
\t\tif (leWeek == null) return true;
\t\tvar weekBefore:String = leWeek.weekBefore;
\t\tif (leWeek.startUnlocked || weekBefore == null || weekBefore.length == 0) return false;
\t\treturn (!StoryMenuState.weekCompleted.exists(weekBefore) || !StoryMenuState.weekCompleted.get(weekBefore));
\t}""",
        ),
    )
    for filename, original_lock, safe_lock in lock_patches:
        menu_file = engine / "source" / "states" / filename
        menu_source = menu_file.read_text(encoding="utf-8")
        if "weekBefore == null || weekBefore.length == 0" in menu_source:
            continue
        if menu_source.count(original_lock) != 1:
            raise RuntimeError(f"Cannot locate the unique weekIsLocked() implementation in {filename}.")
        menu_source = menu_source.replace(original_lock, safe_lock, 1)
        menu_file.write_text(menu_source, encoding="utf-8")



def patch_html5_menu_artwork(engine: Path) -> None:
    """Use the four custom repository artworks across the browser menus."""
    main_file = engine / "source" / "states" / "MainMenuState.hx"
    main = main_file.read_text(encoding="utf-8")

    replacements = (
        (
            "magenta = new FlxSprite(-80).loadGraphic(Paths.image('menuDesat'));",
            "magenta = new FlxSprite(-80).loadGraphic(Paths.image('menuMagenta'));",
        ),
        ("magenta.color = 0xFFfd719b;", "magenta.color = 0xFFFFFFFF;"),
        (
            "bg.setGraphicSize(Std.int(bg.width * 1.175));",
            "bg.setGraphicSize(Std.int(bg.width * Math.max(FlxG.width / bg.width, FlxG.height / bg.height)));",
        ),
        (
            "magenta.setGraphicSize(Std.int(magenta.width * 1.175));",
            "magenta.setGraphicSize(Std.int(magenta.width * Math.max(FlxG.width / magenta.width, FlxG.height / magenta.height)));",
        ),
    )
    for original, updated in replacements:
        if updated not in main:
            if main.count(original) != 1:
                raise RuntimeError(f"Cannot uniquely locate MainMenuState artwork line: {original}")
            main = main.replace(original, updated, 1)
    main_file.write_text(main, encoding="utf-8")

    freeplay_file = engine / "source" / "states" / "FreeplayState.hx"
    freeplay = freeplay_file.read_text(encoding="utf-8")
    freeplay_old = """\t\tbg = new FlxSprite().loadGraphic(Paths.image('menuDesat'));
\t\tbg.antialiasing = ClientPrefs.data.antialiasing;
\t\tadd(bg);
\t\tbg.screenCenter();"""
    freeplay_new = """\t\tbg = new FlxSprite().loadGraphic(Paths.image('menuDesat'));
\t\tbg.antialiasing = ClientPrefs.data.antialiasing;
\t\tvar bgScale:Float = Math.max(FlxG.width / bg.width, FlxG.height / bg.height);
\t\tbg.setGraphicSize(Std.int(bg.width * bgScale));
\t\tbg.updateHitbox();
\t\tadd(bg);
\t\tbg.screenCenter();"""
    if freeplay_new not in freeplay:
        if freeplay.count(freeplay_old) != 1:
            raise RuntimeError("Cannot locate FreeplayState's custom background setup.")
        freeplay = freeplay.replace(freeplay_old, freeplay_new, 1)
    freeplay_file.write_text(freeplay, encoding="utf-8")

    story_file = engine / "source" / "states" / "StoryMenuState.hx"
    story = story_file.read_text(encoding="utf-8")
    story_old = """\t\t} else {
\t\t\tbgSprite.loadGraphic(Paths.image('menubackgrounds/menu_' + assetName));
\t\t}"""
    story_new = """\t\t} else {
\t\t\tbgSprite.loadGraphic(Paths.image('menubackgrounds/menu_' + assetName));
\t\t\tvar bgScale:Float = Math.max(FlxG.width / bgSprite.width, FlxG.height / bgSprite.height);
\t\t\tbgSprite.setGraphicSize(Std.int(bgSprite.width * bgScale));
\t\t\tbgSprite.updateHitbox();
\t\t\tbgSprite.screenCenter(X);
			bgSprite.y = 56;
\t\t}"""
    if story_new not in story:
        if story.count(story_old) != 1:
            raise RuntimeError("Cannot locate StoryMenuState's week-background setup.")
        story = story.replace(story_old, story_new, 1)
    story_file.write_text(story, encoding="utf-8")


def patch_html5_note_type_config(engine: Path) -> None:
    """Safely handle missing or malformed optional note-type configs on HTML5."""
    config_file = engine / "source" / "backend" / "NoteTypesConfig.hx"
    source = config_file.read_text(encoding="utf-8")
    marker = "// HTML5 note-type missing-config guard"
    old = """\t\tvar str:String = Paths.getTextFromFile('custom_notetypes/$name.txt');
\t\tif(str == null || !str.contains(':') || !str.contains('=')) noteTypesData.set(name, null);"""
    new = """\t\tvar str:String = Paths.getTextFromFile('custom_notetypes/$name.txt');
\t\t// HTML5 note-type missing-config guard
\t\t// A chart may reference a note type with no optional property file.
\t\t// Return immediately: CoolUtil.listFromString must never receive null.
\t\tif(name == null || name.length == 0 || str == null || (!str.contains(':') && !str.contains('=')))
\t\t{
\t\t\tnoteTypesData.set(name, null);
\t\t\treturn null;
\t\t}"""
    if marker not in source:
        if source.count(old) != 1:
            raise RuntimeError("Cannot locate the unique NoteTypesConfig.loadNoteTypeData parser.")
        source = source.replace(old, new, 1)
        config_file.write_text(source, encoding="utf-8")
    elif "return null;" not in source[source.index(marker):source.index("var parsed:Array<NoteTypeProperty>", source.index(marker))]:
        raise RuntimeError("Existing note-type guard is present but does not return before parsing.")

    # Keep the shared string-list helper safe as a second line of defense.
    # Some HTML5 asset lookups can return null for absent optional text files.
    cool_file = engine / "source" / "backend" / "CoolUtil.hx"
    cool = cool_file.read_text(encoding="utf-8")
    cool_marker = "// HTML5 null-safe text list"
    if cool_marker not in cool:
        old_list = """\tinline public static function listFromString(string:String):Array<String>
\t{
\t\tvar daList:Array<String> = [];
\t\tdaList = string.trim().split('\\n');"""
        new_list = """\tinline public static function listFromString(string:String):Array<String>
\t{
\t\t// HTML5 null-safe text list
\t\tif (string == null || string.length == 0) return [];
\t\tvar daList:Array<String> = [];
\t\tdaList = string.trim().split('\\n');"""
        if cool.count(old_list) != 1:
            raise RuntimeError("Cannot locate the unique CoolUtil.listFromString implementation.")
        cool_file.write_text(cool.replace(old_list, new_list, 1), encoding="utf-8")

def patch_html5_stage_updates(engine: Path) -> None:
    """Update native BaseStage objects every frame, as the original stage Lua expects."""
    play_file = engine / "source" / "states" / "PlayState.hx"
    source = play_file.read_text(encoding="utf-8")
    marker = "\t\tstagesFunc(function(stage:BaseStage) stage.update(elapsed));"
    if marker not in source:
        anchor = "\t\tsuper.update(elapsed);"
        if source.count(anchor) != 1:
            raise RuntimeError("Cannot uniquely locate PlayState.update()'s super.update() call.")
        source = source.replace(anchor, anchor + "\n" + marker, 1)
        play_file.write_text(source, encoding="utf-8")


def patch_html5_south_extra_characters(engine: Path) -> None:
    """Replace the Lua-created Kyle, corrupted Kyle, Clyde and Craig actors on HTML5."""
    play_file = engine / "source" / "states" / "PlayState.hx"
    source = play_file.read_text(encoding="utf-8")

    class_marker = "class PlayState extends MusicBeatState\n{"
    fields = """class PlayState extends MusicBeatState
{
\tvar southBoyfriendSilhouetteActive:Bool = false;
\tvar southDadSilhouetteActive:Bool = false;
\tvar southGfSilhouetteActive:Bool = false;
\tvar southKyleSilhouetteActive:Bool = false;
\tvar southExtraKyle:Character;
\tvar southExtraKyleCorrupted:Character;
\tvar southExtraCraig:Character;
\tvar southExtraCledy:Character;

\tfunction tintSouthSilhouetteCharacter(character:Character, enabled:Bool, duration:Float):Void
\t{
\t\tif (character == null) return;
\t\tvar target:FlxColor = enabled ? FlxColor.BLACK : FlxColor.WHITE;
\t\tFlxTween.cancelTweensOf(character, ["color"]);
\t\tif (duration <= 0) character.color = target;
\t\telse FlxTween.color(character, duration, character.color, target, {ease: FlxEase.linear});
\t}

\tfunction tintSouthSilhouetteMap(characters:Map<String, Character>, enabled:Bool, duration:Float):Void
\t{
\t\tif (characters == null) return;
\t\tfor (characterName in characters.keys())
\t\t\ttintSouthSilhouetteCharacter(characters.get(characterName), enabled, duration);
\t}

\tfunction enforceSouthRoleVisibility():Void
\t{
\t\tif (curStage != "south") return;

\t\t// Each Psych role group must contain exactly one visible actor. The
\t\t// chart swaps characters repeatedly; hiding only the last pointer can
\t\t// leave older cached sprites visible after a sequence of swaps.
\t\tif (boyfriendGroup != null)
\t\t{
\t\t\tfor (member in boyfriendGroup.members)
\t\t\t{
\t\t\t\tif (member == null) continue;
\t\t\t\tif (member != boyfriend)
\t\t\t\t{
\t\t\t\t\tmember.alpha = 0;
\t\t\t\t\tmember.visible = false;
\t\t\t\t}
\t\t\t\telse member.visible = true;
\t\t\t}
\t\t}
\t\tif (dadGroup != null)
\t\t{
\t\t\tfor (member in dadGroup.members)
\t\t\t{
\t\t\t\tif (member == null) continue;
\t\t\t\tif (member != dad)
\t\t\t\t{
\t\t\t\t\tmember.alpha = 0;
\t\t\t\t\tmember.visible = false;
\t\t\t\t}
\t\t\t\telse member.visible = true;
\t\t\t}
\t\t}
\t\tif (gfGroup != null)
\t\t{
\t\t\tfor (member in gfGroup.members)
\t\t\t{
\t\t\t\tif (member == null) continue;
\t\t\t\tif (member != gf)
\t\t\t\t{
\t\t\t\t\tmember.alpha = 0;
\t\t\t\t\tmember.visible = false;
\t\t\t\t}
\t\t\t\telse member.visible = true;
\t\t\t}
\t\t}
\t}

\tfunction applySouthSilhouetteState():Void
\t{
\t\tif (curStage != "south") return;
\t\tenforceSouthRoleVisibility();
\t\ttintSouthSilhouetteMap(boyfriendMap, southBoyfriendSilhouetteActive, 0);
\t\ttintSouthSilhouetteMap(dadMap, southDadSilhouetteActive, 0);
\t\ttintSouthSilhouetteMap(gfMap, southGfSilhouetteActive, 0);
\t\ttintSouthSilhouetteCharacter(boyfriend, southBoyfriendSilhouetteActive, 0);
\t\ttintSouthSilhouetteCharacter(dad, southDadSilhouetteActive, 0);
\t\ttintSouthSilhouetteCharacter(gf, southGfSilhouetteActive, 0);
\t\ttintSouthSilhouetteCharacter(southExtraKyle, southKyleSilhouetteActive, 0);
\t\ttintSouthSilhouetteCharacter(southExtraKyleCorrupted, southKyleSilhouetteActive, 0);
\t}

\tpublic function setSouthSilhouette(enabled:Bool, duration:Float):Void
\t{
\t\tif (curStage != "south") return;
\t\tenforceSouthRoleVisibility();
\t\tsouthBoyfriendSilhouetteActive = enabled;
\t\tsouthDadSilhouetteActive = enabled;
\t\tsouthGfSilhouetteActive = enabled;
\t\tsouthKyleSilhouetteActive = enabled;
\t\t// The intro silhouette can begin before any Kyle note is hit. Restore
\t\t// the normal Kyle actor here so the silhouette is present independently
\t\t// of note callbacks; the chart's later alpha events still control exits.
\t\tif (enabled && southExtraKyle != null)
\t\t{
\t\t\tsouthExtraKyle.visible = true;
\t\t\tsouthExtraKyle.alpha = 1;
\t\t}
\t\ttintSouthSilhouetteMap(boyfriendMap, enabled, duration);
\t\ttintSouthSilhouetteMap(dadMap, enabled, duration);
\t\ttintSouthSilhouetteMap(gfMap, enabled, duration);
\t\ttintSouthSilhouetteCharacter(boyfriend, enabled, duration);
\t\ttintSouthSilhouetteCharacter(dad, enabled, duration);
\t\ttintSouthSilhouetteCharacter(gf, enabled, duration);
\t\ttintSouthSilhouetteCharacter(southExtraKyle, enabled, duration);
\t\ttintSouthSilhouetteCharacter(southExtraKyleCorrupted, enabled, duration);
\t}

\tpublic function setSouthBoyfriendSilhouette(enabled:Bool, duration:Float):Void
\t{
\t\tif (curStage != "south") return;
\t\tenforceSouthRoleVisibility();
\t\tsouthBoyfriendSilhouetteActive = enabled;
\t\ttintSouthSilhouetteMap(boyfriendMap, enabled, duration);
\t\ttintSouthSilhouetteCharacter(boyfriend, enabled, duration);
\t}

\tfunction setSouthExtraCharacterFps(character:Character, fps:Int):Void
\t{
\t\tif (character == null || character.animation == null) return;
\t\tfor (name in ["idle", "singLEFT", "singDOWN", "singUP", "singRIGHT"])
\t\t{
\t\t\tvar animation = character.animation.getByName(name);
\t\t\tif (animation != null) animation.frameRate = fps;
\t\t}
\t}

\tfunction insertSouthExtraCharacter(character:Character):Void
\t{
\t\tif (character == null) return;
\t\t// The original Lua-created actors are added before the regular character
\t\t// groups. Keep that layer order so they do not cover Cartman/Kenny/etc.
\t\tvar stageIndex:Int = members.indexOf(gfGroup);
\t\tif (stageIndex >= 0) insert(stageIndex, character);
\t\telse add(character);
\t}

\tfunction createSouthExtraCharacters():Void
\t{
\t\tif (curStage != "south" || southExtraKyle != null) return;

\t\t// Kyle is a separate singer for the chart's 112 "kyle" notes; the
\t\t// small BGSprite named "kyle" is only the stage prop, not this actor.
\t\tsouthExtraKyle = new Character(600, 100, "kyle");
\t\tsouthExtraKyle.singDuration = 6;
\t\tsouthExtraKyle.addOffset("singLEFT", 70, -48);
\t\tsetSouthExtraCharacterFps(southExtraKyle, 20);
\t\tsouthExtraKyle.alpha = 1;
\t\tsouthExtraKyle.visible = true;
\t\tinsertSouthExtraCharacter(southExtraKyle);

\t\tsouthExtraKyleCorrupted = new Character(600, 100, "kyle c");
\t\tsouthExtraKyleCorrupted.singDuration = 6;
\t\tsetSouthExtraCharacterFps(southExtraKyleCorrupted, 15);
\t\tsouthExtraKyleCorrupted.alpha = 0;
\t\tsouthExtraKyleCorrupted.visible = false;
\t\tinsertSouthExtraCharacter(southExtraKyleCorrupted);

\t\t// These two independent actors receive the chart's cledyNOTE and
\t\t// craignote arrows; normal BF animation is intentionally suppressed.
\t\tsouthExtraCraig = new Character(1670, 400, "craig");
\t\tsouthExtraCraig.singDuration = 6;
\t\tsouthExtraCraig.addOffset("idle", -10, -65);
\t\tsouthExtraCraig.addOffset("singLEFT", 69, -96);
\t\tsouthExtraCraig.addOffset("singDOWN", 25, -104);
\t\tsouthExtraCraig.addOffset("singUP", 110, -43);
\t\tsouthExtraCraig.addOffset("singRIGHT", -82, -70);
\t\tsetSouthExtraCharacterFps(southExtraCraig, 17);
\t\tsouthExtraCraig.alpha = 0;
\t\tsouthExtraCraig.visible = false;
\t\tinsertSouthExtraCharacter(southExtraCraig);

\t\tsouthExtraCledy = new Character(700, 220, "cledy");
\t\tsouthExtraCledy.singDuration = 6;
\t\tsouthExtraCledy.addOffset("idle", -10, -65);
\t\tsouthExtraCledy.addOffset("singLEFT", 77, -69);
\t\tsouthExtraCledy.addOffset("singDOWN", -3, -109);
\t\tsouthExtraCledy.addOffset("singUP", -15, -31);
\t\tsouthExtraCledy.addOffset("singRIGHT", -81, -62);
\t\tsetSouthExtraCharacterFps(southExtraCledy, 18);
\t\tsouthExtraCledy.alpha = 0;
\t\tsouthExtraCledy.visible = false;
\t\tinsertSouthExtraCharacter(southExtraCledy);
\t}

\tpublic function setSouthExtraCharacterAlpha(tag:String, target:Float, duration:Float = 0):Bool
\t{
\t\tif (curStage != "south" || tag == null || Math.isNaN(target)) return false;
\t\tvar actor:Character = null;
\t\tswitch (tag.toLowerCase())
\t\t{
\t\t\tcase "kyle1": actor = southExtraKyle;
\t\t\tcase "kyle c": actor = southExtraKyleCorrupted;
\t\t\tcase "cledy s": actor = southExtraCledy;
\t\t\tcase "craig s": actor = southExtraCraig;
\t\t}
\t\tif (actor == null) return false;
\t\tif (target < 0) target = 0;
\t\tif (target > 1) target = 1;
\t\tif (Math.isNaN(duration) || duration < 0) duration = 0;
\t\tFlxTween.cancelTweensOf(actor, ["alpha"]);
\t\tif (target > 0.01) actor.visible = true;
\t\tif (duration <= 0)
\t\t{
\t\t\tactor.alpha = target;
\t\t\tactor.visible = target > 0.01;
\t\t}
\t\telse
\t\t{
\t\t\tFlxTween.tween(actor, {alpha: target}, duration, {
\t\t\t\tease: FlxEase.linear,
\t\t\t\tonComplete: function(_:FlxTween) {
\t\t\t\t\tactor.visible = target > 0.01;
\t\t\t\t}
\t\t\t});
\t\t}
\t\treturn true;
\t}

\tfunction updateSouthExtraCharacterVisibility():Void
\t{
\t\tif (curStage != "south") return;
\t\tenforceSouthRoleVisibility();
\t\tvar songMs:Float = Conductor.songPosition;
\t\t// The chart itself controls the fade-in points; these guards only
\t\t// hide the extra actors after their final note/scene has completed.
\t\tif (southExtraCledy != null && songMs >= 263606.9)
\t\t{
\t\t\tsouthExtraCledy.alpha = 0;
\t\t\tsouthExtraCledy.visible = false;
\t\t}
\t\tif (southExtraCraig != null && songMs >= 306565.5)
\t\t{
\t\t\tsouthExtraCraig.alpha = 0;
\t\t\tsouthExtraCraig.visible = false;
\t\t}
\t}

\tfunction animateSouthExtraCharacterForNote(note:Note):Void
\t{
\t\tif (curStage != "south" || note == null) return;
\t\tvar actor:Character = null;
\t\tvar songMs:Float = Conductor.songPosition;
\t\tswitch (note.noteType == null ? "" : note.noteType.toLowerCase())
\t\t{
\t\t\tcase "kyle":
\t\t\t\tif (southExtraKyle != null && southExtraKyle.visible && southExtraKyle.alpha > 0.01)
\t\t\t\t\tactor = southExtraKyle;
\t\t\t\telse if (southExtraKyleCorrupted != null && southExtraKyleCorrupted.visible
\t\t\t\t\t&& southExtraKyleCorrupted.alpha > 0.01)
\t\t\t\t\tactor = southExtraKyleCorrupted;
\t\t\tcase "cledynote":
\t\t\t\tif (southExtraCledy != null && southExtraCledy.visible && southExtraCledy.alpha > 0.01)
\t\t\t\t\tactor = southExtraCledy;
\t\t\tcase "craignote":
\t\t\t\tif (southExtraCraig != null && southExtraCraig.visible && southExtraCraig.alpha > 0.01)
\t\t\t\t\tactor = southExtraCraig;
\t\t}
\t\t// A custom note may animate an extra singer only while the chart's
\t\t// alpha events have that singer enabled. Never resurrect a hidden actor
\t\t// or overwrite an in-progress scripted fade with alpha = 1.
\t\tif (actor == null || !actor.visible || actor.alpha <= 0.01) return;
\t\tvar direction:Int = Std.int(Math.abs(note.noteData));
\t\tif (direction < 0 || direction >= singAnimations.length) return;
\t\tvar animationName:String = singAnimations[direction];
\t\tif (actor.animation.getByName(animationName) == null) return;
\t\tactor.playAnim(animationName, true);
\t\tactor.holdTimer = 0;
\t}
"""
    if "var southExtraKyle:Character;" not in source:
        if source.count(class_marker) != 1:
            raise RuntimeError("Cannot locate PlayState class declaration for extra South actors.")
        source = source.replace(class_marker, fields, 1)

    # Create the actors once the normal character groups and characters exist,
    # while still placing the extras behind the normal gameplay characters.
    create_marker = "\t\tstagesFunc(function(stage:BaseStage) stage.createPost());"
    create_code = "\t\tcreateSouthExtraCharacters();\n" + create_marker
    if "createSouthExtraCharacters();" not in source:
        if source.count(create_marker) != 1:
            raise RuntimeError("Cannot locate PlayState stage createPost() call.")
        source = source.replace(create_marker, create_code, 1)

    # Character objects are state members and update through super.update().
    update_marker = "\t\tsuper.update(elapsed);"
    update_code = update_marker + "\n\t\tupdateSouthExtraCharacterVisibility();"
    if "updateSouthExtraCharacterVisibility();" not in source:
        if source.count(update_marker) != 1:
            raise RuntimeError("Cannot locate PlayState.update() super call for extra actors.")
        source = source.replace(update_marker, update_code, 1)

    # Route custom note types to their dedicated actors on both player and
    # opponent hits; the Note.hx port suppresses the default character sing.
    opponent_marker = "\t\tif(note.noteType == 'Hey!' && dad.animOffsets.exists('hey')) {"
    opponent_code = "\t\tanimateSouthExtraCharacterForNote(note);\n" + opponent_marker
    if "animateSouthExtraCharacterForNote(note);" not in source:
        if source.count(opponent_marker) != 1:
            raise RuntimeError("Cannot locate opponentNoteHit() custom actor insertion point.")
        source = source.replace(opponent_marker, opponent_code, 1)

    good_marker = "\t\tif(!note.noAnimation) {"
    good_func_start = source.find("public function goodNoteHit(note:Note):Void")
    if good_func_start < 0:
        raise RuntimeError("Cannot locate goodNoteHit() for custom actors.")
    good_func_end = source.find("\n\tpublic function invalidateNote", good_func_start)
    if good_func_end < 0:
        raise RuntimeError("Cannot locate end of goodNoteHit().")
    good_body = source[good_func_start:good_func_end]
    if "animateSouthExtraCharacterForNote(note);" not in good_body:
        if good_body.count(good_marker) != 1:
            raise RuntimeError("Cannot locate goodNoteHit() note animation block.")
        abs_pos = good_func_start + good_body.index(good_marker)
        source = source[:abs_pos] + "\t\tanimateSouthExtraCharacterForNote(note);\n" + source[abs_pos:]

    change_event_start = source.find("case 'Change Character':")
    if change_event_start < 0:
        raise RuntimeError("Cannot locate Change Character event for South silhouette persistence.")
    change_event_end = source.find("case 'Change Scroll Speed':", change_event_start)
    if change_event_end < 0:
        raise RuntimeError("Cannot locate end of Change Character event.")
    change_event = source[change_event_start:change_event_end]
    reload_line = "\t\t\t\treloadHealthBarColors();"
    if "applySouthSilhouetteState();" not in change_event:
        if change_event.count(reload_line) != 1:
            raise RuntimeError("Cannot uniquely locate Change Character health-bar refresh.")
        change_event = change_event.replace(
            reload_line,
            reload_line + "\n\t\t\t\tif (curStage == 'south') applySouthSilhouetteState();",
            1,
        )
        source = source[:change_event_start] + change_event + source[change_event_end:]

    play_file.write_text(source, encoding="utf-8")


def patch_html5_character_swap_visibility(engine: Path) -> None:
    """Make cached chart characters visible whenever a Change Character event selects them."""
    play_file = engine / "source" / "states" / "PlayState.hx"
    source = play_file.read_text(encoding="utf-8")
    swaps = (
        (
            "boyfriend",
            """var lastAlpha:Float = boyfriend.alpha;
							boyfriend.alpha = 0.00001;
							boyfriend = boyfriendMap.get(value2);
							boyfriend.alpha = lastAlpha;""",
            """var lastAlpha:Float = boyfriend.alpha;
							boyfriend.alpha = 0;
							boyfriend.visible = false;
							boyfriend = boyfriendMap.get(value2);
							boyfriend.visible = true;
							boyfriend.alpha = lastAlpha;""",
        ),
        (
            "dad",
            """var lastAlpha:Float = dad.alpha;
							dad.alpha = 0.00001;
							dad = dadMap.get(value2);""",
            """var lastAlpha:Float = dad.alpha;
							dad.alpha = 0;
							dad.visible = false;
							dad = dadMap.get(value2);
							dad.visible = true;
							dad.alpha = lastAlpha;""",
        ),
        (
            "gf",
            """var lastAlpha:Float = gf.alpha;
								gf.alpha = 0.00001;
								gf = gfMap.get(value2);
								gf.alpha = lastAlpha;""",
            """var lastAlpha:Float = gf.alpha;
								gf.alpha = 0;
								gf.visible = false;
								gf = gfMap.get(value2);
								gf.visible = true;
								gf.alpha = lastAlpha;""",
        ),
    )
    for name, old, new in swaps:
        if new in source:
            continue
        if source.count(old) != 1:
            raise RuntimeError(f"Cannot uniquely locate the {name} Change Character swap block.")
        source = source.replace(old, new, 1)
    play_file.write_text(source, encoding="utf-8")


def patch_note_types(engine: Path) -> None:
    note_file = engine / "source" / "objects" / "Note.hx"
    source = note_file.read_text(encoding="utf-8")
    marker = "\t\t\t\tcase 'GF Sing':\n\t\t\t\t\tgfNote = true;"
    addition = (
        "\t\t\t\tcase 'kyle' | 'cledyNOTE' | 'craignote':\n"
        "\t\t\t\t\t// These chart note types suppress sing animations in their source Lua scripts.\n"
        "\t\t\t\t\tnoAnimation = true;\n"
        "\t\t\t\t\tif (mustPress) ignoreNote = false;\n"
        + marker
    )
    if "// The source mod marks Kyle notes" not in source:
        if source.count(marker) != 1:
            raise RuntimeError("Cannot locate the Psych Engine 0.7.3 GF Sing note-type switch.")
        source = source.replace(marker, addition, 1)
        note_file.write_text(source, encoding="utf-8")


def patch_stage_registration(engine: Path) -> None:
    play_file = engine / "source" / "states" / "PlayState.hx"
    source = play_file.read_text(encoding="utf-8")
    marker = "\t\t\tcase 'stage': new states.stages.StageWeek1(); //Week 1"
    insertion = "\t\t\tcase 'south': new states.stages.South(); // Bloodbath Spanish Mix HTML5 stage\n" + marker
    if "case 'south': new states.stages.South();" not in source:
        if source.count(marker) != 1:
            raise RuntimeError("Cannot locate the Psych Engine 0.7.3 stage registration switch.")
        source = source.replace(marker, insertion, 1)
        play_file.write_text(source, encoding="utf-8")


def prepare(engine: Path, mod: Path) -> dict[str, object]:
    shared = engine / "assets" / "shared"
    shared.mkdir(parents=True, exist_ok=True)

    # Embed mod resources into asset folders already included by Project.xml.
    copy_tree(mod / "images", shared / "images")

    # The custom artwork is committed at the repository root. Copy it after the
    # mod package so these four user-supplied menu images are the active versions.
    custom_art = {
        "menu.png": shared / "images" / "menuBG.png",
        "menublue.png": shared / "images" / "menubackgrounds" / "menu_LC.png",
        "menudesat.png": shared / "images" / "menuDesat.png",
        "menumagenta.png": shared / "images" / "menuMagenta.png",
    }
    for source_name, destination in custom_art.items():
        source_image = engine.parent / source_name
        if not source_image.is_file():
            raise FileNotFoundError(f"Missing custom menu artwork in repository root: {source_image}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_image, destination)
    copy_tree(mod / "characters", shared / "characters")
    copy_tree(mod / "data" / SONG, shared / "data" / SONG)
    custom_note_type_count = copy_tree(mod / "custom_notetypes", shared / "custom_notetypes")

    stages_destination = shared / "stages"
    stages_destination.mkdir(parents=True, exist_ok=True)
    stage_file_count = copy_tree(mod / "stages", stages_destination)

    # Shader source files are TEXT assets read from the shared library.
    shader_file_count = copy_tree(mod / "shaders", shared / "shaders")

    weeks_destination = shared / "weeks"
    weeks_destination.mkdir(parents=True, exist_ok=True)
    week_source = mod / "weeks" / f"{WEEK}.json"
    if not week_source.is_file():
        raise FileNotFoundError(f"Missing week file: {week_source}")

    # This browser build embeds one playable chart, whose only chart file is
    # bloodbath-spanish-mix-hard.json. Make the week visible/unlocked in both
    # menus and make Hard the sole offered difficulty so both menu paths resolve
    # the exact chart that is actually embedded.
    week_data = json.loads(week_source.read_text(encoding="utf-8"))
    if not isinstance(week_data, dict):
        raise RuntimeError("The LC week metadata must be a JSON object.")

    display_song = " ".join(part.capitalize() for part in SONG.split("-"))
    source_songs = week_data.get("songs")
    source_song = source_songs[0] if isinstance(source_songs, list) and source_songs else []
    song_character = source_song[1] if isinstance(source_song, list) and len(source_song) > 1 and isinstance(source_song[1], str) and source_song[1] else "bf"
    song_color = source_song[2] if isinstance(source_song, list) and len(source_song) > 2 else week_data.get("freeplayColor")
    if not isinstance(song_color, list) or len(song_color) < 3 or not all(isinstance(value, int) for value in song_color[:3]):
        song_color = [146, 113, 253]

    week_data["songs"] = [[display_song, song_character, song_color[:3]]]
    characters = week_data.get("weekCharacters")
    if not isinstance(characters, list) or len(characters) != 3 or not all(isinstance(value, str) and value for value in characters):
        week_data["weekCharacters"] = ["dad", "bf", "gf"]
    # StoryMenuState resolves this value as menubackgrounds/menu_<name>.png.
    # The supplied archive contains menu_LC.png (case-sensitive on Pages).
    background_candidates = ("LC", "lc", "")
    background_name = ""
    for candidate in background_candidates:
        if not candidate:
            continue
        if (shared / "images" / "menubackgrounds" / f"menu_{candidate}.png").is_file():
            background_name = candidate
            break
    week_data["weekBackground"] = background_name

    # MenuItem loads storymenu/<week-file-name>.png. There is no LC.png in
    # the supplied package or stock engine assets, so add a real bundled
    # fallback card to prevent the Story Menu from requesting a missing image.
    storymenu_dir = shared / "images" / "storymenu"
    storymenu_dir.mkdir(parents=True, exist_ok=True)
    storymenu_card = storymenu_dir / f"{WEEK}.png"
    if not storymenu_card.is_file():
        fallback_card = storymenu_dir / "week1.png"
        if not fallback_card.is_file():
            fallback_card = storymenu_dir / "tutorial.png"
        if not fallback_card.is_file():
            raise FileNotFoundError("No stock story menu card is available for the LC week.")
        shutil.copy2(fallback_card, storymenu_card)
    week_data["storyName"] = week_data.get("storyName") if isinstance(week_data.get("storyName"), str) and week_data.get("storyName") else display_song
    week_data["weekName"] = week_data.get("weekName") if isinstance(week_data.get("weekName"), str) and week_data.get("weekName") else display_song
    week_data["weekBefore"] = ""
    week_data["startUnlocked"] = True
    week_data["hiddenUntilUnlocked"] = False
    week_data["hideStoryMode"] = False
    week_data["hideFreeplay"] = False
    week_data["difficulties"] = "Hard"
    normalized_week = weeks_destination / week_source.name
    normalized_week.write_text(json.dumps(week_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (weeks_destination / "weekList.txt").write_text(WEEK + "\n", encoding="utf-8")

    if (mod / "fonts").is_dir():
        copy_tree(mod / "fonts", engine / "assets" / "fonts")

    sound_count = copy_audio_folder(mod / "sounds", shared / "sounds")
    song_destination = engine / "assets" / "songs" / SONG
    song_count = copy_audio_folder(mod / "songs" / SONG, song_destination)
    if not any(p.stem.lower() == "inst" and p.suffix.lower() in {".ogg", ".mp3"}
               for p in song_destination.iterdir()):
        raise FileNotFoundError("The browser song library is missing Inst.ogg/Inst.mp3.")

    chart_file = shared / "data" / SONG / CHART
    if not chart_file.is_file():
        raise FileNotFoundError(f"Chart was not copied: {chart_file}")
    chart_data = json.loads(chart_file.read_text(encoding="utf-8"))
    song_data = chart_data.get("song", chart_data)
    if not isinstance(song_data, dict):
        raise RuntimeError("Unexpected chart JSON format: the song object is missing.")
    # The source chart starts with "stan sin", whose character definition uses
    # the transparent BFblank image. Use the real Stan sprite from the start so
    # the opening South-stage silhouette effect has an actual character to tint.
    # The existing step-465 transition still restores his normal colors.
    if song_data.get("player1") == "stan sin":
        song_data["player1"] = "stan"
    # The archive contains Inst.ogg but no Voices.ogg.
    song_data["needsVoices"] = False
    song_data["stage"] = "south"

    # Copy the mod configs and create empty no-op configs for chart note types
    # without custom properties, so HTML5 never loads a missing TEXT asset.
    used_note_types = sorted(chart_note_type_names(song_data))
    custom_note_type_dir = shared / "custom_notetypes"
    custom_note_type_dir.mkdir(parents=True, exist_ok=True)
    generated_empty_note_type_configs: list[str] = []
    note_type_config_files: list[str] = []
    for note_type in used_note_types:
        if Path(note_type).name != note_type or "/" in note_type or "\\" in note_type:
            raise RuntimeError(f"Unsafe chart note-type name: {note_type!r}")
        config_path = ensure_exact_case_file(custom_note_type_dir, Path(f"{note_type}.txt"))
        if config_path is None:
            config_path = custom_note_type_dir / f"{note_type}.txt"
            config_path.write_text("", encoding="utf-8")
            generated_empty_note_type_configs.append(note_type)
        note_type_config_files.append(config_path.relative_to(shared).as_posix())

    chart_file.write_text(json.dumps(chart_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Story Mode can request the unsuffixed chart name even when the LC week
    # advertises Hard as its only difficulty. Keep the real -hard chart and
    # provide the exact base-name alias requested by the HTML5 runtime.
    fallback_chart_file = chart_file.with_name(f"{SONG}.json")
    shutil.copy2(chart_file, fallback_chart_file)
    if json.loads(fallback_chart_file.read_text(encoding="utf-8")) != chart_data:
        raise RuntimeError(f"Chart fallback did not match the Hard chart: {fallback_chart_file}")

    # Validate every character selected by the chart, including every Change Character event.
    active_characters = sorted(chart_character_ids(song_data))
    active_character_assets: list[str] = []
    for character_id in active_characters:
        active_character_assets.extend(validate_character_asset(shared, character_id))

    # Remove only unused character definitions whose referenced sprite/atlas is
    # absent. Never remove a definition selected by the chart.
    removed_unused_characters: list[str] = []
    active_character_set = set(active_characters)
    for definition_file in sorted((shared / "characters").glob("*.json")):
        if definition_file.stem in active_character_set:
            continue
        try:
            definition = json.loads(definition_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            definition = None
        image_id = definition.get("image") if isinstance(definition, dict) else None
        valid_image = False
        if isinstance(image_id, str) and image_id:
            image_id = image_id.removesuffix(".png")
            image_png = shared / "images" / f"{image_id}.png"
            atlas_files = [
                shared / "images" / f"{image_id}.xml",
                shared / "images" / f"{image_id}.txt",
                shared / "images" / f"{image_id}.json",
            ]
            animate_folder = shared / "images" / image_id
            animate_ok = (animate_folder / "Animation.json").is_file() and any(animate_folder.glob("spritemap*.png"))
            valid_image = (image_png.is_file() and any(path.is_file() for path in atlas_files)) or animate_ok
        if not valid_image:
            definition_file.unlink()
            removed_unused_characters.append(definition_file.stem)

    south_stage_assets = validate_south_stage_assets(shared)

    # Fail clearly instead of silently omitting media that this pinned HTML5
    # target cannot load.
    unsupported_audio = []
    for audio_root in (mod / "sounds", mod / "songs" / SONG):
        if audio_root.is_dir():
            unsupported_audio.extend(
                path.relative_to(mod).as_posix()
                for path in audio_root.rglob("*")
                if path.is_file() and path.suffix.lower() in {".wav", ".m4a", ".aac", ".flac", ".wma"}
            )
    if unsupported_audio:
        raise RuntimeError(
            "HTML5 audio supports MP3/OGG only; unsupported source files: "
            + ", ".join(unsupported_audio)
        )

    video_root = mod / "videos"
    video_extensions = {".mp4", ".webm", ".mov", ".avi", ".mkv", ".m4v", ".ogv"}
    unsupported_videos = sorted(
        path.relative_to(mod).as_posix()
        for path in video_root.rglob("*")
        if path.is_file() and path.suffix.lower() in video_extensions
    ) if video_root.is_dir() else []
    if unsupported_videos:
        raise RuntimeError(
            "This pinned Psych Engine HTML5 target has no enabled video backend; "
            "refusing to omit source video files: " + ", ".join(unsupported_videos)
        )

    patch_html5_platform_features(engine)
    patch_html5_ogg_fallback(engine)
    patch_html5_animate_io(engine)
    patch_html5_engine_source(engine)
    patch_html5_week_loading(engine)
    patch_html5_menu_guards(engine)
    patch_html5_menu_artwork(engine)
    patch_html5_note_type_config(engine)
    patch_html5_character_swap_visibility(engine)
    patch_html5_stage_updates(engine)
    patch_html5_south_extra_characters(engine)
    patch_note_types(engine)
    patch_stage_registration(engine)
    stage_file = engine / "source" / "states" / "stages" / "South.hx"
    stage_file.write_text(SOUTH_HX, encoding="utf-8")

    event_counts: Counter[str] = Counter()
    note_counts: Counter[str] = Counter()
    event_timeline: list[dict[str, object]] = []
    for event_group in song_data.get("events", []):
        if not isinstance(event_group, list) or len(event_group) < 2 or not isinstance(event_group[1], list):
            continue
        try:
            event_time_ms = float(event_group[0])
        except (TypeError, ValueError):
            continue
        for event in event_group[1]:
            if not isinstance(event, list) or not event:
                continue
            event_name = str(event[0])
            event_counts[event_name] += 1
            event_timeline.append({
                "timeMs": round(event_time_ms, 3),
                "name": event_name,
                "value1": event[1] if len(event) > 1 else "",
                "value2": event[2] if len(event) > 2 else "",
            })
    event_timeline.sort(key=lambda item: float(item["timeMs"]))
    for section in song_data.get("notes", []):
        if not isinstance(section, dict):
            continue
        for note in section.get("sectionNotes", []):
            if isinstance(note, list) and len(note) > 3 and note[3]:
                note_counts[str(note[3])] += 1

    return {
        "modFolder": mod.name,
        "song": SONG,
        "week": WEEK,
        "chart": CHART,
        "chartFallback": f"data/{SONG}/{SONG}.json",
        "menuModes": {"storyMode": True, "freeplay": True},
        "weekVisible": {"storyMode": not week_data["hideStoryMode"], "freeplay": not week_data["hideFreeplay"]},
        "availableDifficulties": ["Hard"],
        "storyMenuCard": f"images/storymenu/{WEEK}.png",
        "storyMenuBackground": week_data["weekBackground"],
        "customMenuArtwork": ["menu.png", "menublue.png", "menudesat.png", "menumagenta.png"],
        "songSections": len(song_data.get("notes", [])),
        "noteCount": sum(len(section.get("sectionNotes", [])) for section in song_data.get("notes", []) if isinstance(section, dict)),
        "events": dict(event_counts),
        "eventTimeline": event_timeline,
        "noteTypes": dict(note_counts),
        "embeddedSongAudioFiles": song_count,
        "embeddedSoundFiles": sound_count,
        "embeddedStageFiles": stage_file_count,
        "embeddedShaderFiles": shader_file_count,
        "activeCharacters": active_characters,
        "activeCharacterAssetFiles": sorted(set(active_character_assets)),
        "southStageAssetFiles": sorted(set(south_stage_assets)),
        "removedUnusedBrokenCharacterDefinitions": removed_unused_characters,
        "assetManifestFiles": collect_asset_paths(engine),
        "assetInventory": {
            "sharedImages": sum(1 for path in (shared / "images").rglob("*") if path.is_file()),
            "characterDefinitions": sum(1 for path in (shared / "characters").rglob("*.json") if path.is_file()),
            "stageFiles": sum(1 for path in stages_destination.rglob("*") if path.is_file()),
            "songDataFiles": sum(1 for path in (shared / "data" / SONG).rglob("*") if path.is_file()),
            "shaderFiles": sum(1 for path in (shared / "shaders").rglob("*") if path.is_file()) if (shared / "shaders").is_dir() else 0,
            "copiedSoundFiles": sound_count,
            "copiedSongAudioFiles": song_count,
        },
        "unsupportedVideoFiles": unsupported_videos,
        "usedNoteTypes": used_note_types,
        "customNoteTypeConfigFiles": note_type_config_files,
        "generatedEmptyNoteTypeConfigs": generated_empty_note_type_configs,
        "embeddedCustomNoteTypeFiles": custom_note_type_count + len(generated_empty_note_type_configs),
        "noteTypePort": ["kyle", "GF Sing (native Psych Engine)"],
        "stagePort": "south (initial Haxe recreation; non-core Lua effects remain unported)",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path, help="Original ZIP or extracted mod folder")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    engine = args.engine.resolve()
    package = args.package.resolve()
    if not (engine / "Project.xml").is_file():
        raise FileNotFoundError(f"Psych Engine source not found: {engine}")
    if not package.exists():
        raise FileNotFoundError(f"Mod package not found: {package}")
    if package.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory(prefix="bloodbath-spanish-") as temp:
            extraction = Path(temp)
            safe_extract(package, extraction)
            mod = find_mod_root(extraction)
            report = prepare(engine, mod)
    else:
        mod = find_mod_root(package)
        report = prepare(engine, mod)

    encoded = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    print("NOTE: This is an initial HTML5 port, not full Lua/event parity.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

using TMPro;
using UnityEngine;
using UnityEngine.Localization.Settings;
#if VALIDATE
using System.Collections.Generic;
using UnityEngine.Localization;
using UnityEngine.Localization.Components;
#endif

internal static class StatIconLayout
{
    internal const float TextGap = 2f;

    internal static void Initialize()
    {
        TMPro_EventManager.TEXT_CHANGED_EVENT.Add(OnTextChanged);
    }

    private static void OnTextChanged(Object changed)
    {
        if (!(changed is TMP_Text label))
            return;

        var card = label.GetComponentInParent<StatsDialogueLocalization>(true);
        if (card == null || card.icons == null || card.offsetsEnglish == null
            || LocalizationSettings.SelectedLocale?.Identifier.Code != "en")
            return;

        if (!TryGetTextLeft(label.textInfo, out float textLeft))
            return;

        for (int i = 0; i < card.icons.Length && i < card.offsetsEnglish.Length; i++)
        {
            if (!(card.icons[i] is RectTransform icon) || icon.parent != label.transform)
                continue;

            var position = icon.localPosition;
            float rightOffset = IconRight(icon) - position.x;
            float x = Mathf.Min(card.offsetsEnglish[i], textLeft - TextGap - rightOffset);
            if (Mathf.Abs(position.x - x) > 0.001f)
                icon.localPosition = new Vector3(x, position.y, position.z);
        }
    }

    internal static bool TryGetTextLeft(TMP_TextInfo text, out float left)
    {
        left = float.PositiveInfinity;
        for (int i = 0; i < text.characterCount; i++)
        {
            var glyph = text.characterInfo[i];
            if (glyph.isVisible)
            {
                float bottom = Mathf.Min(glyph.bottomLeft.x, glyph.bottomRight.x);
                float top = Mathf.Min(glyph.topLeft.x, glyph.topRight.x);
                left = Mathf.Min(left, Mathf.Min(bottom, top));
            }
        }
        return !float.IsPositiveInfinity(left);
    }

    internal static float IconRight(RectTransform icon)
    {
        var rect = icon.rect;
        var scale = icon.localScale;
        var rotation = icon.localRotation;
        float right = Mathf.Max(
            (rotation * Vector3.Scale(new Vector3(rect.xMin, rect.yMin), scale)).x,
            (rotation * Vector3.Scale(new Vector3(rect.xMin, rect.yMax), scale)).x,
            (rotation * Vector3.Scale(new Vector3(rect.xMax, rect.yMin), scale)).x,
            (rotation * Vector3.Scale(new Vector3(rect.xMax, rect.yMax), scale)).x);
        return icon.localPosition.x + right;
    }

#if VALIDATE
    internal static bool ValidateCards(Locale locale)
    {
        int checkedIcons = 0;
        int originalOverlaps = 0;
        int failures = 0;
        foreach (var card in Object.FindObjectsByType<StatsDialogueLocalization>(
            FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            var recall = card.GetComponent<StatsBallRecallDialogue>();
            bool enableRecallAfter = recall != null && recall.enabled && !recall.gameObject.activeInHierarchy;
            if (enableRecallAfter)
                recall.enabled = false;  // In the probe, no live ball button supplies recall values.
            var inactive = new List<GameObject>();
            for (var node = card.transform; node != null; node = node.parent)
                if (!node.gameObject.activeSelf)
                    inactive.Add(node.gameObject);
            for (int j = inactive.Count - 1; j >= 0; j--)
                inactive[j].SetActive(true);
            Canvas.ForceUpdateCanvases();

            for (int i = 0; i < card.icons.Length; i++)
            {
                if (!(card.icons[i] is RectTransform icon) || icon.parent == null)
                    continue;
                var label = icon.parent.GetComponent<TMP_Text>();
                var localized = icon.parent.GetComponent<LocalizeStringEvent>();
                if (label == null || localized == null)
                    continue;
                var reference = localized.StringReference;
                var value = LocalizationSettings.StringDatabase.GetLocalizedString(
                    reference.TableReference, reference.TableEntryReference, locale);
                if (string.IsNullOrEmpty(value))
                    continue;

                var savedPosition = icon.localPosition;
                string savedText = label.text;
                icon.localPosition = new Vector3(card.offsetsEnglish[i], savedPosition.y, savedPosition.z);
                float oldRight = IconRight(icon);
                label.text = value;
                label.ForceMeshUpdate(true, true);
                if (!TryGetTextLeft(label.textInfo, out float textLeft))
                {
                    failures++;
                    Debug.Log($"[Russian localization] No glyphs for {card.name}: {value}; active={label.isActiveAndEnabled}; count={label.textInfo.characterCount}");
                }
                else
                {
                    checkedIcons++;
                    if (textLeft < oldRight) originalOverlaps++;
                    float gap = textLeft - IconRight(icon);
                    if (gap + 0.01f < TextGap) failures++;
                    Debug.Log($"[Russian localization] {card.name}: {value} gap={gap:F2} old={textLeft - oldRight:F2}");
                }
                label.text = savedText;
                icon.localPosition = savedPosition;
            }
            foreach (var obj in inactive)
                obj.SetActive(false);
            if (enableRecallAfter)
                recall.enabled = true;
        }
        Debug.Log($"[Russian localization] Card icons checked={checkedIcons}, previous overlaps={originalOverlaps}, failures={failures}");
        return checkedIcons > 0 && originalOverlaps > 0 && failures == 0;
    }
#endif
}

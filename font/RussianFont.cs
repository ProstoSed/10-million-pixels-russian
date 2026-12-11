#if VALIDATE
using System;
using System.Collections;
using UnityEngine.Localization.Settings;
#endif
using TMPro;
using UnityEngine;

public sealed class RussianFont : MonoBehaviour
{
    private const string RussianLetters =
        "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя…";

    public static void Initialize()
    {
        var fallback = TMP_FontAsset.CreateFontAsset("Arial", "Regular", 48);
        if (fallback == null || !fallback.TryAddCharacters(RussianLetters, out _))
        {
            Debug.LogError("[Russian localization] The fallback font could not load Cyrillic.");
            return;
        }
        fallback.name = "Russian localization fallback";
        fallback.hideFlags = HideFlags.HideAndDontSave;
        TMP_Settings.fallbackFontAssets.Insert(0, fallback);
        StatIconLayout.Initialize();

#if VALIDATE
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-validateRussianLocalization") >= 0)
        {
            var validation = new GameObject("Validate Russian localization");
            DontDestroyOnLoad(validation);
            validation.AddComponent<RussianFont>().StartCoroutine(Validate(fallback));
        }
#endif
    }

#if VALIDATE
    private static IEnumerator Validate(TMP_FontAsset fallback)
    {
        yield return LocalizationSettings.InitializationOperation;
        var locale = LocalizationSettings.AvailableLocales.GetLocale("en");
        var names = new[] { "Ability", "BallStatsDialogue", "Color", "Credits", "End", "FullClear", "Golden",
            "GoldenTree", "Languages", "LoadingScreen", "MainMenu", "PauseMenu", "Prelude", "Settings",
            "SkillTree", "Tutorial" };
        int rows = 0;
        string play = null;
        foreach (var name in names)
        {
            var request = LocalizationSettings.StringDatabase.GetTableAsync(name + "Strings", locale);
            yield return request;
            if (request.Result == null) continue;
            rows += request.Result.Count;
            if (name == "MainMenu") play = request.Result.GetEntry(648596367519744)?.LocalizedValue;
        }
        Debug.Log($"[Russian localization] {rows} rows; UI table value: {play}; Cyrillic glyphs: {fallback.characterTable.Count}");
        yield return new WaitForSecondsRealtime(2);
        var label = new GameObject("Validate Russian glyphs").AddComponent<TextMeshPro>();
        label.text = play ?? "";
        label.ForceMeshUpdate();
        bool glyphs = label.textInfo.characterCount == label.text.Length;
        for (int i = 0; glyphs && i < label.text.Length; i++)
        {
            var glyph = label.textInfo.characterInfo[i];
            glyphs = glyph.textElement != null && glyph.textElement.unicode == label.text[i] && glyph.isVisible;
        }
        Debug.Log($"[Russian localization] TextMeshPro produced the correct visible glyphs: {glyphs}");
        bool cards = StatIconLayout.ValidateCards(locale);
        Application.Quit(rows == 176 && play == "Играть" && glyphs && cards ? 0 : 1);
    }
#endif
}

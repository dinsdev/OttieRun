using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;

namespace OttieRun.Tests
{
    /// <summary>
    /// The iPhone prepares the shaders in this list behind the loading screen. One that is missing
    /// stops the first run after an install, when it is first drawn.
    /// </summary>
    public class ShaderListTests
    {
        [Test]
        public void The_iPhone_prepares_every_shader()
        {
            var list = File.ReadAllText("Assets/Settings/iPhone.graphicsstate");
            var ours = Directory.GetFiles("Assets/Shaders", "*.shader", SearchOption.AllDirectories)
                .Select(file => Regex.Match(File.ReadAllText(file), "^Shader \"(.+?)\"", RegexOptions.Multiline).Groups[1].Value).ToArray();
            Assert.That(ours, Is.Not.Empty);
            Assert.That(ours.Where(name => !list.Contains($"\"shaderName\": \"{name}\"")), Is.Empty,
                "Record the list again on the iPhone, with OTTIE_STATES in DeviceCheck");
        }
    }
}

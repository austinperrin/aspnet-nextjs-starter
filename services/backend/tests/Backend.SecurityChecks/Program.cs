using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using System.Text;
using Backend.Api.Identity;
using Backend.Api.Configuration;
using Microsoft.AspNetCore.Identity;

const string candidate = "synthetic passphrase for testing";
var digest = Convert.ToHexString(SHA1.HashData(Encoding.UTF8.GetBytes(candidate)));
var handler = new FakeHandler();
using var client = new HttpClient(handler);
var screening = new PasswordScreening(client);

await Expect(PasswordScreeningResult.InvalidLength, "short");
if (handler.Calls != 0) throw new InvalidOperationException("Invalid input contacted the service.");
handler.Body = PaddedResponse($"{digest[5..]}:2");
await Expect(PasswordScreeningResult.Compromised, candidate);
if (handler.LastPath != "/range/" + digest[..5] || !handler.Padding)
  throw new InvalidOperationException("The lookup did not use a padded prefix request.");
handler.Body = PaddedResponse($"{digest[5..]}:0");
await Expect(PasswordScreeningResult.Accepted, candidate);
handler.Body = "bad response";
await Expect(PasswordScreeningResult.Unavailable, candidate);
handler.Status = HttpStatusCode.ServiceUnavailable;
await Expect(PasswordScreeningResult.Unavailable, candidate);
handler.Status = HttpStatusCode.OK;
handler.Body = new string('A', 128 * 1024 + 1);
await Expect(PasswordScreeningResult.Unavailable, candidate);
handler.Fail = true;
await Expect(PasswordScreeningResult.Unavailable, candidate);
handler.Fail = false;
handler.Body = PaddedResponse($"{digest[5..]}:0");
await Expect(PasswordScreeningResult.Accepted, new string('a', 256));
await Expect(PasswordScreeningResult.Accepted, string.Concat(Enumerable.Repeat("😀", 15)));
await Expect(PasswordScreeningResult.InvalidLength, string.Concat(Enumerable.Repeat("😀", 14)));
await Expect(PasswordScreeningResult.InvalidLength, new string('a', 1025));

var account = new Account();
var hasher = PasswordHashing.Create();
var hash = hasher.HashPassword(account, candidate);
if (!hash.StartsWith("$argon2id$v=19$m=32768,t=4,p=1$", StringComparison.Ordinal) ||
    hasher.VerifyHashedPassword(account, hash, candidate) == PasswordVerificationResult.Failed ||
    hasher.VerifyHashedPassword(account, hash, "incorrect") != PasswordVerificationResult.Failed)
  throw new InvalidOperationException("Argon2id password verification failed.");
var legacy = new PasswordHasher<Account>().HashPassword(account, candidate);
if (hasher.VerifyHashedPassword(account, legacy, candidate) != PasswordVerificationResult.SuccessRehashNeeded)
  throw new InvalidOperationException("An existing Identity hash was not marked for upgrade.");
Console.WriteLine("Password screening and hashing checks passed.");

if (!OperatingSystem.IsWindows())
{
  var temporaryRoot = OperatingSystem.IsMacOS() ? "/private/tmp" : "/tmp";
  var directory = Path.Combine(temporaryRoot, "backend-config-check-" + Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(directory);
  try
  {
    var path = Path.Combine(directory, "runtime.json");
    File.WriteAllText(path, "{\"databaseConnection\":\"Host=127.0.0.1;Database=backend_test_example;Username=disposable\"}");
    File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
    if (!SetupConnection.Load(path).Contains("backend_test_example", StringComparison.Ordinal))
      throw new InvalidOperationException("Private runtime configuration was not loaded.");
    Reject(() => SetupConnection.Load(null));
    File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.GroupRead);
    Reject(() => SetupConnection.Load(path));
    File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
    var link = Path.Combine(directory, "linked.json");
    File.CreateSymbolicLink(link, path);
    Reject(() => SetupConnection.Load(link));
    File.WriteAllText(path, "{\"databaseConnection\":\"a\",\"databaseConnection\":\"b\"}");
    Reject(() => SetupConnection.Load(path));
    using var rsa = RSA.Create(2048);
    var request = new CertificateRequest("CN=synthetic", rsa, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
    using var certificate = request.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-1), DateTimeOffset.UtcNow.AddDays(1));
    var encoded = Convert.ToBase64String(certificate.Export(X509ContentType.Pkcs12));
    File.WriteAllText(path, JsonSerializer.Serialize(new
    {
      databaseConnection = "Host=127.0.0.1;Database=backend_test_example;Username=disposable",
      protectionApplication = "synthetic",
      protectionCertificatePfx = encoded,
      protectionCertificatePassword = "",
      previousCertificates = new[] { new { protectionCertificatePfx = encoded, protectionCertificatePassword = "" } },
    }));
    using var runtime = RuntimeConfiguration.Load(path);
    if (!runtime.CurrentCertificate.HasPrivateKey || runtime.ApplicationName != "synthetic" ||
        runtime.PreviousCertificates.Length != 1 || !runtime.PreviousCertificates[0].HasPrivateKey)
      throw new InvalidOperationException("Runtime certificate configuration was not loaded.");
    File.WriteAllText(path, "{\"databaseConnection\":\"Host=127.0.0.1;Database=example;Username=disposable\"}");
    Reject(() => RuntimeConfiguration.Load(path));
  }
  finally
  {
    Directory.Delete(directory, recursive: true);
  }
  Console.WriteLine("Private setup configuration checks passed.");
}

async Task Expect(PasswordScreeningResult expected, string password)
{
  if (await screening.CheckAsync(password) != expected)
    throw new InvalidOperationException($"Expected screening result {expected}.");
}

static string PaddedResponse(string record) => string.Concat(Enumerable.Repeat(record + "\r\n", 800));

static void Reject(Action action)
{
  try { action(); }
  catch (InvalidOperationException) { return; }
  throw new InvalidOperationException("Invalid runtime configuration was accepted.");
}

sealed class FakeHandler : HttpMessageHandler
{
  public string Body { get; set; } = "";
  public HttpStatusCode Status { get; set; } = HttpStatusCode.OK;
  public int Calls { get; private set; }
  public string? LastPath { get; private set; }
  public bool Padding { get; private set; }
  public bool Fail { get; set; }
  protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
  {
    Calls++;
    if (Fail) throw new HttpRequestException();
    LastPath = request.RequestUri?.AbsolutePath;
    Padding = request.Headers.TryGetValues("Add-Padding", out var values) && values.Contains("true");
    return Task.FromResult(new HttpResponseMessage(Status) { Content = new StringContent(Body) });
  }
}

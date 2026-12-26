using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

namespace Backend.Api.Configuration;

/// <summary>Required runtime values loaded from the private delivery boundary.</summary>
public sealed class RuntimeConfiguration : IDisposable
{
  public required string DatabaseConnection { get; init; }
  public required string ApplicationName { get; init; }
  public required X509Certificate2 CurrentCertificate { get; init; }
  public required X509Certificate2[] PreviousCertificates { get; init; }

  public static RuntimeConfiguration Load(string? path)
  {
    using var document = SetupConnection.Read(path);
    var root = document.RootElement;
    var connection = SetupConnection.GetConnection(root);
    var applicationName = RequiredString(root, "protectionApplication", allowEmpty: false);
    var certificates = new List<X509Certificate2>();
    try
    {
      certificates.Add(LoadCertificate(root));
      var previous = root.EnumerateObject().Where(item => item.NameEquals("previousCertificates")).ToArray();
      if (previous.Length > 1 || (previous.Length == 1 && previous[0].Value.ValueKind != JsonValueKind.Array))
        throw new InvalidOperationException("Invalid previous certificate configuration.");
      if (previous.Length == 1)
      {
        if (previous[0].Value.GetArrayLength() > 8)
          throw new InvalidOperationException("Too many previous certificates.");
        foreach (var item in previous[0].Value.EnumerateArray()) certificates.Add(LoadCertificate(item));
      }
      if (certificates[0].NotBefore.ToUniversalTime() > DateTime.UtcNow ||
          certificates[0].NotAfter.ToUniversalTime() <= DateTime.UtcNow)
        throw new InvalidOperationException("The current certificate is not valid at this time.");
      return new RuntimeConfiguration
      {
        DatabaseConnection = connection,
        ApplicationName = applicationName,
        CurrentCertificate = certificates[0],
        PreviousCertificates = certificates.Skip(1).ToArray(),
      };
    }
    catch
    {
      foreach (var certificate in certificates) certificate.Dispose();
      throw;
    }
  }

  private static X509Certificate2 LoadCertificate(JsonElement item)
  {
    if (item.ValueKind != JsonValueKind.Object) throw new InvalidOperationException("Invalid certificate configuration.");
    var encoded = RequiredString(item, "protectionCertificatePfx", allowEmpty: false);
    var password = RequiredString(item, "protectionCertificatePassword", allowEmpty: true);
    var bytes = Convert.FromBase64String(encoded);
    try
    {
      var flags = OperatingSystem.IsMacOS() ? X509KeyStorageFlags.DefaultKeySet : X509KeyStorageFlags.EphemeralKeySet;
      var certificate = X509CertificateLoader.LoadPkcs12(bytes, password, flags);
      try
      {
        using var key = certificate.GetRSAPrivateKey();
        if (key is null) throw new InvalidOperationException("A certificate with an RSA private key is required.");
        return certificate;
      }
      catch
      {
        certificate.Dispose();
        throw;
      }
    }
    finally
    {
      System.Security.Cryptography.CryptographicOperations.ZeroMemory(bytes);
    }
  }

  private static string RequiredString(JsonElement item, string name, bool allowEmpty)
  {
    var properties = item.EnumerateObject().Where(property => property.NameEquals(name)).ToArray();
    if (properties.Length != 1 || properties[0].Value.ValueKind != JsonValueKind.String)
      throw new InvalidOperationException("Required runtime configuration is missing.");
    var value = properties[0].Value.GetString()!;
    if (!allowEmpty && string.IsNullOrWhiteSpace(value))
      throw new InvalidOperationException("Required runtime configuration is missing.");
    return value;
  }

  public void Dispose()
  {
    CurrentCertificate.Dispose();
    foreach (var certificate in PreviousCertificates) certificate.Dispose();
  }
}

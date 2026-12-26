using Backend.Api.Identity;
using Microsoft.AspNetCore.DataProtection;
using System.Security.Cryptography.X509Certificates;

namespace Backend.Api.Configuration;

public static class DataProtectionSetup
{
  /// <summary>Configure a shared, certificate-protected PostgreSQL key ring.</summary>
  public static IDataProtectionBuilder AddBackendDataProtection(
    this IServiceCollection services,
    string applicationName,
    X509Certificate2 currentCertificate,
    params X509Certificate2[] previousCertificates)
  {
    ArgumentNullException.ThrowIfNull(services);
    ArgumentException.ThrowIfNullOrWhiteSpace(applicationName);
    ArgumentNullException.ThrowIfNull(currentCertificate);
    ArgumentNullException.ThrowIfNull(previousCertificates);
    if (!currentCertificate.HasPrivateKey ||
        previousCertificates.Any(certificate => certificate is null || !certificate.HasPrivateKey))
    {
      throw new ArgumentException("Protection certificates must include private keys.");
    }

    var decryptionCertificates = new[] { currentCertificate }.Concat(previousCertificates).ToArray();
    return services.AddDataProtection()
      .SetApplicationName(applicationName)
      .PersistKeysToDbContext<IdentityContext>()
      .ProtectKeysWithCertificate(currentCertificate)
      .UnprotectKeysWithAnyCertificate(decryptionCertificates);
  }
}

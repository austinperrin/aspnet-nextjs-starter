using System.Globalization;
using System.Net;
using System.Security.Cryptography;
using System.Text;

namespace Backend.Api.Identity;

public enum PasswordScreeningResult { Accepted, InvalidLength, Compromised, Unavailable }

/// <summary>Checks candidate passwords before a local credential is created.</summary>
public sealed class PasswordScreening(HttpClient httpClient)
{
  private const int MaxResponseBytes = 128 * 1024;

  public async Task<PasswordScreeningResult> CheckAsync(string password, CancellationToken cancellationToken = default)
  {
    ArgumentNullException.ThrowIfNull(password);
    if (password.EnumerateRunes().Count() < 15 || Encoding.UTF8.GetByteCount(password) > 1024)
    {
      return PasswordScreeningResult.InvalidLength;
    }

    // SHA-1 is the lookup format required by the range API, not a password storage algorithm.
    var digest = Convert.ToHexString(SHA1.HashData(Encoding.UTF8.GetBytes(password)));
    using var request = new HttpRequestMessage(HttpMethod.Get,
      new Uri($"https://api.pwnedpasswords.com/range/{digest[..5]}"));
    request.Headers.TryAddWithoutValidation("Add-Padding", "true");
    request.Headers.UserAgent.ParseAdd("backend-password-screening/1.0");
    try
    {
      using var response = await httpClient.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancellationToken);
      if (response.StatusCode != HttpStatusCode.OK ||
          response.Content.Headers.ContentLength > MaxResponseBytes)
      {
        return PasswordScreeningResult.Unavailable;
      }

      await using var stream = await response.Content.ReadAsStreamAsync(cancellationToken);
      using var buffer = new MemoryStream();
      var chunk = new byte[4096];
      int count;
      while ((count = await stream.ReadAsync(chunk, cancellationToken)) > 0)
      {
        if (buffer.Length + count > MaxResponseBytes) return PasswordScreeningResult.Unavailable;
        buffer.Write(chunk, 0, count);
      }

      var body = Encoding.ASCII.GetString(buffer.ToArray());
      var lines = body.Split('\n', StringSplitOptions.RemoveEmptyEntries);
      // Padded range responses contain at least 800 records; reject truncated bodies.
      if (lines.Length < 800 || lines.Length > 1000) return PasswordScreeningResult.Unavailable;
      var found = false;
      foreach (var raw in lines)
      {
        var line = raw.TrimEnd('\r');
        if (line.Length < 37 || line[35] != ':' ||
            !line[..35].All(Uri.IsHexDigit) ||
            !long.TryParse(line[36..], NumberStyles.None, CultureInfo.InvariantCulture, out var occurrences))
        {
          return PasswordScreeningResult.Unavailable;
        }
        found |= occurrences > 0 && string.Equals(line[..35], digest[5..], StringComparison.OrdinalIgnoreCase);
      }
      return found ? PasswordScreeningResult.Compromised : PasswordScreeningResult.Accepted;
    }
    catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
    {
      return PasswordScreeningResult.Unavailable;
    }
    catch (HttpRequestException)
    {
      return PasswordScreeningResult.Unavailable;
    }
    catch (IOException)
    {
      return PasswordScreeningResult.Unavailable;
    }
  }
}

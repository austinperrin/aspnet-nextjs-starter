using Backend.Api.Operations;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapLiveness();

app.Run();

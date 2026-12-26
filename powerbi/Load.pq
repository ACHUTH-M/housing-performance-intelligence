// Name this blank query Load. Root is a text parameter ending in a backslash.
(file as text, dates as list, numbers as list) as table =>
let
    Raw = Csv.Document(File.Contents(Root & file & ".csv"), [Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    Clean = Table.ReplaceValue(Headers,"",null,Replacer.ReplaceValue,Table.ColumnNames(Headers)),
    Types = List.Transform(dates, each {_, type date}) & List.Transform(numbers, each {_, type number}),
    Typed = Table.TransformColumnTypes(Clean, Types, "en-GB")
in Typed
